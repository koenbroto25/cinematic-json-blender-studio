"""Typed, fail-closed ToolGateway for scoped read, patch proposal and test actions.

No shell, eval, arbitrary process, direct patch application, or model-controlled
command construction is exposed by this gateway.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from cinematic_studio.ai.agent_contracts import AgentContractValidator


class ToolGatewayError(RuntimeError):
    pass


class ToolGateway:
    TEST_PROFILES = {
        "contracts": ["tests/test_agent_contracts.py", "tests/test_agent_runtime_safety.py"],
        "ai": ["tests/test_nemotron_provider.py", "tests/test_mission_orchestrator.py"],
        "blender": ["tests/test_blender_adapter.py", "tests/test_blender_worker.py"],
        "full": ["tests/test_contract.py", "tests/test_ai_workforce.py",
                 "tests/test_agent_contracts.py", "tests/test_agent_runtime_safety.py"],
    }
    SECRET_PATTERNS = (
        re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    )

    def __init__(self, workspace_root: Path, *, contracts: AgentContractValidator | None = None,
                 timeout_seconds: int = 300, output_limit: int = 200_000):
        self.root = Path(workspace_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.contracts = contracts or AgentContractValidator()
        self.timeout_seconds = max(1, min(int(timeout_seconds), 600))
        self.output_limit = max(4096, min(int(output_limit), 1_000_000))
        self.directory = self.root / ".agent-toolgateway"
        self.patch_dir = self.directory / "patch-proposals"
        self.patch_dir.mkdir(parents=True, exist_ok=True)

    def _resolve(self, relative: str) -> Path:
        if not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative:
            raise ToolGatewayError("Unsafe workspace path")
        path = PurePosixPath(relative)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
            raise ToolGatewayError("Unsafe workspace path")
        target = (self.root / Path(*path.parts)).resolve(strict=False)
        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise ToolGatewayError("Workspace path escapes the project root") from exc
        return target

    def _authorized(self, relative: str, authorized: list[str]) -> Path:
        target = self._resolve(relative)
        roots = [self._resolve(item) for item in authorized]
        if not any(target == root or root in target.parents for root in roots):
            raise ToolGatewayError("Path is outside the task-authorized scope")
        return target

    def _run_tests(self, profile: str) -> dict[str, Any]:
        paths = self.TEST_PROFILES.get(profile)
        if not paths:
            raise ToolGatewayError("Unknown registered test profile")
        command = [sys.executable, "-m", "unittest", *paths, "-v"]
        env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "LANG") if key in os.environ}
        try:
            result = subprocess.run(command, cwd=self.root, env=env, shell=False,
                                    capture_output=True, text=True, timeout=self.timeout_seconds,
                                    check=False)
        except subprocess.TimeoutExpired as exc:
            stdout = (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            return {"status": "timeout", "returncode": None,
                    "stdout": stdout[-self.output_limit:], "stderr": "Registered test profile timed out"}
        return {"status": "passed" if result.returncode == 0 else "failed",
                "returncode": result.returncode,
                "stdout": result.stdout[-self.output_limit:],
                "stderr": result.stderr[-self.output_limit:],
                "command_profile": profile}

    def execute(self, request: dict[str, Any]) -> dict[str, Any]:
        checked = self.contracts.validate_tool_request(request)
        if not checked.get("valid"):
            raise ToolGatewayError("Tool request denied: " + "; ".join(checked.get("errors", [])))
        operation = request["operation"]
        args = request["arguments"]
        authorized = request["workspace_scope"]["authorized_paths"]
        base = {"request_id": request["request_id"], "operation": operation, "completed_at": datetime.now(timezone.utc).isoformat()}

        if operation == "repository.read":
            relative = args.get("path")
            if not isinstance(relative, str):
                raise ToolGatewayError("repository.read requires a relative path")
            path = self._authorized(relative, authorized)
            if not path.is_file() or path.stat().st_size > self.output_limit:
                raise ToolGatewayError("File is missing, not regular, or exceeds the read limit")
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                raise ToolGatewayError("File is not readable UTF-8 text") from exc
            return {**base, "status": "success", "data": {"path": relative, "content": content}}

        if operation == "patch.propose":
            relative = args.get("path")
            patch_text = args.get("patch_text")
            if not isinstance(relative, str) or not isinstance(patch_text, str) or not patch_text.strip():
                raise ToolGatewayError("patch.propose requires path and non-empty patch_text")
            self._authorized(relative, authorized)
            if len(patch_text.encode("utf-8")) > 100_000:
                raise ToolGatewayError("Patch proposal exceeds 100 KB")
            digest = hashlib.sha256(patch_text.encode("utf-8")).hexdigest()
            artifact = {"artifact_version": "1.0.0", "request_id": request["request_id"],
                        "target_path": relative, "patch_sha256": digest,
                        "patch_text": patch_text, "status": "proposed",
                        "created_at": base["completed_at"]}
            destination = self.patch_dir / f"{request['request_id']}.json"
            if destination.exists():
                raise ToolGatewayError("Patch proposal request_id already exists")
            fd, temporary = tempfile.mkstemp(prefix=".patch-", suffix=".tmp", dir=self.patch_dir)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(artifact, handle, ensure_ascii=False, indent=2)
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(temporary, destination)
            finally:
                if os.path.exists(temporary):
                    os.unlink(temporary)
            return {**base, "status": "proposed", "data": {"artifact": destination.relative_to(self.root).as_posix(),
                    "patch_sha256": digest, "applied": False}}

        if operation == "tests.run":
            profile = args.get("profile")
            result = self._run_tests(profile)
            return {**base, "status": result["status"], "data": result}

        if operation == "blender.scene.validate":
            scene = args.get("scene")
            result = self.contracts.validate("blender_scene", scene)
            if result["valid"]:
                result = self.contracts.validate_scene_semantics(scene)
            return {**base, "status": "success" if result["valid"] else "invalid", "data": result}

        raise ToolGatewayError(f"Operation is not yet implemented by this gateway: {operation}")
