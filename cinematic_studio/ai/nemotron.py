"""NVIDIA NIM Nemotron provider with fail-closed privacy and bounded inference.

The provider is deliberately independent of agent orchestration. It accepts only
approved context references, never executes returned tool calls, and keeps
credentials outside project files and run manifests.
"""
from __future__ import annotations

import ipaddress
import json
import os
import re
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import urlparse


class NemotronError(RuntimeError):
    """Normalized provider failure with no credential-bearing response body."""

    def __init__(self, code: str, message: str, *, retryable: bool = False,
                 status_code: int | None = None):
        super().__init__(message)
        self.code = code
        self.retryable = retryable
        self.status_code = status_code


@dataclass(frozen=True)
class NemotronConfig:
    endpoint_url: str
    model_id: str
    credential_ref: str = "env:NVIDIA_NIM_API_KEY"
    timeout_seconds: float = 45.0
    max_retries: int = 2
    max_output_tokens: int = 2048
    max_input_chars: int = 60000
    allow_external_context: bool = False

    def __post_init__(self) -> None:
        parsed = urlparse(self.endpoint_url)
        host = (parsed.hostname or "").casefold()
        if (parsed.scheme != "https" or not parsed.netloc or not host or parsed.username or parsed.password
                or parsed.query or parsed.fragment or any(ch.isspace() for ch in self.endpoint_url)):
            raise ValueError("Nemotron endpoint must be a clean HTTPS URL without embedded credentials")
        if host == "localhost" or host.endswith((".localhost", ".local")):
            raise ValueError("Nemotron endpoint cannot target a local hostname")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            raise ValueError("Nemotron endpoint cannot target a private or reserved IP address")
        if not self.model_id.strip():
            raise ValueError("Nemotron model_id is required")
        if not 1 <= self.timeout_seconds <= 180:
            raise ValueError("timeout_seconds must be between 1 and 180")
        if not 0 <= self.max_retries <= 3:
            raise ValueError("max_retries must be between 0 and 3")
        if not 1 <= self.max_output_tokens <= 32768:
            raise ValueError("max_output_tokens is outside the supported safety bound")
        if not 100 <= self.max_input_chars <= 250000:
            raise ValueError("max_input_chars is outside the supported safety bound")


class CredentialResolver:
    """Resolve secret references from environment or an optional OS keyring."""

    ENV_REF = re.compile(r"^env:([A-Za-z_][A-Za-z0-9_]*)$")
    KEYRING_REF = re.compile(r"^(keyring|os_keychain):([A-Za-z0-9_.-]+)\.([A-Za-z0-9_.-]+)$")

    def resolve(self, reference: str) -> str:
        match = self.ENV_REF.fullmatch(reference or "")
        if match:
            value = os.environ.get(match.group(1), "")
        else:
            match = self.KEYRING_REF.fullmatch(reference or "")
            if not match:
                raise NemotronError("credential_reference_invalid", "Unsupported credential reference")
            try:
                import keyring  # optional; never required for local-only use
                value = keyring.get_password(match.group(2), match.group(3)) or ""
            except Exception as exc:
                raise NemotronError("credential_store_unavailable",
                                    "Protected credential store is unavailable") from exc
        if not value.strip():
            raise NemotronError("credential_missing", "Nemotron credential is not configured")
        return value.strip()


class NemotronProvider:
    """OpenAI-compatible NVIDIA NIM adapter; returned actions remain proposals."""

    def __init__(self, config: NemotronConfig, *,
                 credential_resolver: CredentialResolver | None = None,
                 opener: Callable[..., Any] | None = None,
                 sleep: Callable[[float], None] = time.sleep):
        self.config = config
        self.credentials = credential_resolver or CredentialResolver()
        self._opener = opener or urllib.request.urlopen
        self._sleep = sleep

    def _url(self, suffix: str) -> str:
        base = self.config.endpoint_url.rstrip("/")
        parsed = urlparse(base)
        if parsed.path.rstrip("/").endswith("/v1") and suffix.startswith("/v1/"):
            suffix = suffix[3:]
        return base + suffix

    def _request(self, method: str, suffix: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        token = self.credentials.resolve(self.config.credential_ref)
        body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            self._url(suffix), data=body, method=method,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json",
                     "Content-Type": "application/json", "User-Agent": "cinematic-json-blender-studio/0.1"},
        )
        attempts = self.config.max_retries + 1
        for attempt in range(attempts):
            try:
                with self._opener(request, timeout=self.config.timeout_seconds) as response:
                    raw = response.read(2_000_001)
                    if len(raw) > 2_000_000:
                        raise NemotronError("response_too_large", "Nemotron response exceeded 2 MB")
                    try:
                        result = json.loads(raw.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        raise NemotronError("invalid_response", "Nemotron returned invalid JSON") from exc
                    if not isinstance(result, dict):
                        raise NemotronError("invalid_response", "Nemotron response must be a JSON object")
                    return result
            except urllib.error.HTTPError as exc:
                status = int(exc.code)
                if status == 401:
                    raise NemotronError("unauthorized", "Nemotron authentication failed", status_code=status) from None
                if status == 403:
                    raise NemotronError("forbidden", "Nemotron access was denied", status_code=status) from None
                if status == 404:
                    raise NemotronError("not_found", "Nemotron endpoint or model was not found", status_code=status) from None
                retryable = status == 429 or status >= 500
                if retryable and attempt + 1 < attempts:
                    retry_after = exc.headers.get("Retry-After", "") if exc.headers else ""
                    try:
                        delay = min(8.0, max(0.0, float(retry_after)))
                    except ValueError:
                        delay = min(4.0, 0.5 * (2 ** attempt))
                    self._sleep(delay)
                    continue
                code = "rate_limited" if status == 429 else ("server_error" if status >= 500 else "request_rejected")
                raise NemotronError(code, f"Nemotron request failed (HTTP {status})",
                                    retryable=retryable, status_code=status) from None
            except (TimeoutError, urllib.error.URLError) as exc:
                if attempt + 1 < attempts:
                    self._sleep(min(4.0, 0.5 * (2 ** attempt)))
                    continue
                raise NemotronError("timeout", "Nemotron request timed out or could not connect",
                                    retryable=True) from None
        raise NemotronError("server_error", "Nemotron request exhausted its retry budget", retryable=True)

    def probe(self) -> dict[str, Any]:
        """Probe the configured model against NIM's model-list endpoint."""
        result = self._request("GET", "/v1/models")
        models = result.get("data")
        if not isinstance(models, list):
            raise NemotronError("invalid_response", "Nemotron model probe returned no model list")
        available = any(isinstance(item, dict) and item.get("id") == self.config.model_id for item in models)
        return {"provider_id": "nvidia_nim", "model_id": self.config.model_id,
                "available": available, "model_count": len(models)}

    def generate(self, messages: list[dict[str, str]], *,
                 response_format: str = "json_object", max_output_tokens: int | None = None,
                 approved_external_context: bool = False,
                 tools: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """Generate content from bounded messages; no implicit context upload."""
        if not isinstance(messages, list) or not messages:
            raise ValueError("At least one message is required")
        if not self.config.allow_external_context and approved_external_context:
            raise NemotronError("privacy_policy_denied", "External context is disabled in provider settings")
        total = 0
        normalized = []
        for item in messages:
            if not isinstance(item, dict) or set(item) != {"role", "content"}:
                raise ValueError("Messages must contain only role and content")
            if item["role"] not in {"system", "user", "assistant"} or not isinstance(item["content"], str):
                raise ValueError("Unsupported message role or content")
            total += len(item["content"])
            normalized.append({"role": item["role"], "content": item["content"]})
        if total > self.config.max_input_chars:
            raise NemotronError("input_too_large", "Approved prompt exceeds the configured input limit")
        limit = self.config.max_output_tokens if max_output_tokens is None else max_output_tokens
        if not 1 <= limit <= self.config.max_output_tokens:
            raise ValueError("max_output_tokens exceeds the configured output budget")
        if response_format not in {"json_object", "text"}:
            raise ValueError("Only json_object and text response formats are supported by this adapter")
        if tools is not None:
            if not isinstance(tools, list) or len(tools) > 8:
                raise ValueError("At most eight declared tool schemas may be supplied")
            for tool in tools:
                function = tool.get("function", {}) if isinstance(tool, dict) else {}
                if (not isinstance(tool, dict) or set(tool) != {"type", "function"} or tool.get("type") != "function"
                        or not isinstance(function, dict)
                        or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,63}", str(function.get("name", "")))
                        or not isinstance(function.get("parameters"), dict)):
                    raise ValueError("Tool declarations must be typed function schemas")
        payload: dict[str, Any] = {
            "model": self.config.model_id, "messages": normalized,
            "max_tokens": limit, "temperature": 0,
        }
        if response_format == "json_object":
            payload["response_format"] = {"type": "json_object"}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        started = time.monotonic()
        response = self._request("POST", "/v1/chat/completions", payload)
        latency_ms = int((time.monotonic() - started) * 1000)
        choices = response.get("choices")
        if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
            raise NemotronError("invalid_response", "Nemotron response contains no completion choice")
        message = choices[0].get("message")
        if not isinstance(message, dict):
            raise NemotronError("invalid_response", "Nemotron completion message is missing")
        content = message.get("content")
        tool_calls = message.get("tool_calls", [])
        if content is None and isinstance(tool_calls, list) and tool_calls:
            content = ""
        if not isinstance(content, str):
            raise NemotronError("invalid_response", "Nemotron completion content is missing")
        parsed = None
        if response_format == "json_object":
            try:
                parsed = json.loads(content)
            except json.JSONDecodeError as exc:
                raise NemotronError("invalid_response", "Nemotron did not return valid JSON") from exc
            if not isinstance(parsed, dict):
                raise NemotronError("invalid_response", "Nemotron JSON output must be an object")
        usage = response.get("usage")
        safe_usage = usage if isinstance(usage, dict) else {}
        return {
            "provider_id": "nvidia_nim", "model_id": self.config.model_id,
            "content": content, "json": parsed,
            "finish_reason": choices[0].get("finish_reason"),
            "latency_ms": latency_ms,
            "usage": {key: safe_usage[key] for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                      if isinstance(safe_usage.get(key), int)},
            "tool_calls": tool_calls if isinstance(tool_calls, list) else [],  # proposals only; never executed here
        }

    def probe_capabilities(self) -> dict[str, Any]:
        """Probe the exact configured model; no capability is inferred from its family name."""
        model = self.probe()
        if not model["available"]:
            return {"provider_id": "nvidia_nim", "model_id": self.config.model_id,
                    "available": False, "structured_output": False, "tool_calling": False,
                    "vision": False}
        structured = False
        tool_calling = False
        try:
            result = self.generate(
                [{"role": "user", "content": "Return exactly one JSON object with the key ready set to true."}],
                response_format="json_object", max_output_tokens=64,
            )
            structured = isinstance(result.get("json"), dict) and result["json"].get("ready") is True
        except NemotronError:
            structured = False
        tool_schema = [{
            "type": "function",
            "function": {"name": "report_capability", "description": "Report that the tool schema was received.",
                         "parameters": {"type": "object", "properties": {"ready": {"type": "boolean"}},
                                        "required": ["ready"], "additionalProperties": False}},
        }]
        try:
            result = self.generate(
                [{"role": "user", "content": "Call report_capability with ready=true."}],
                response_format="text", max_output_tokens=64, tools=tool_schema,
            )
            tool_calling = any(
                isinstance(item, dict) and item.get("type") == "function"
                and isinstance(item.get("function"), dict)
                and item["function"].get("name") == "report_capability"
                for item in result.get("tool_calls", [])
            )
        except NemotronError:
            tool_calling = False
        return {"provider_id": "nvidia_nim", "model_id": self.config.model_id,
                "available": True, "structured_output": structured,
                "tool_calling": tool_calling, "vision": False}

