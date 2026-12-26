from __future__ import annotations

import json
import os
import unittest
from unittest.mock import patch

from cinematic_studio.ai.nemotron import (
    CredentialResolver, NemotronConfig, NemotronError, NemotronProvider,
)


class FakeResponse:
    def __init__(self, value):
        self.value = json.dumps(value).encode("utf-8")
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self, size=-1): return self.value[:size]


class FakeHTTPError(Exception):
    pass


class NemotronProviderTests(unittest.TestCase):
    def setUp(self):
        self.config = NemotronConfig(
            endpoint_url="https://integrate.api.nvidia.com",
            model_id="nvidia/test-nemotron",
            credential_ref="env:TEST_NIM_KEY",
            max_retries=0,
        )
        self.env = patch.dict(os.environ, {"TEST_NIM_KEY": "test-secret"})
        self.env.start()
        self.addCleanup(self.env.stop)


    def test_endpoint_path_normalizes_openai_v1_prefix(self):
        root_provider = NemotronProvider(self.config)
        versioned = NemotronProvider(NemotronConfig(
            endpoint_url="https://integrate.api.nvidia.com/v1",
            model_id="nvidia/test-nemotron",
            credential_ref="env:TEST_NIM_KEY",
        ))
        self.assertEqual("https://integrate.api.nvidia.com/v1/models",
                         root_provider._url("/v1/models"))
        self.assertEqual("https://integrate.api.nvidia.com/v1/models",
                         versioned._url("/v1/models"))
        self.assertEqual("https://integrate.api.nvidia.com/v1/chat/completions",
                         versioned._url("/v1/chat/completions"))

    def test_config_rejects_insecure_endpoint_and_embedded_secret(self):
        with self.assertRaises(ValueError):
            NemotronConfig("http://localhost:8000", "model")
        with self.assertRaises(ValueError):
            NemotronConfig("https://user:secret@example.com", "model")

    def test_missing_credentials_fail_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(NemotronError) as caught:
                CredentialResolver().resolve("env:ABSENT_NIM_KEY")
        self.assertEqual("credential_missing", caught.exception.code)

    def test_generation_uses_bounded_openai_compatible_request(self):
        captured = {}
        def opener(request, timeout):
            captured["url"] = request.full_url
            captured["headers"] = dict(request.header_items())
            captured["payload"] = json.loads(request.data.decode("utf-8"))
            captured["timeout"] = timeout
            return FakeResponse({"choices": [{"message": {"content": '{"approved":true}', "tool_calls": []},
                                               "finish_reason": "stop"}],
                                 "usage": {"prompt_tokens": 12, "completion_tokens": 4, "total_tokens": 16}})
        result = NemotronProvider(self.config, opener=opener).generate(
            [{"role": "user", "content": "Return a JSON object."}], response_format="json_object"
        )
        self.assertEqual("https://integrate.api.nvidia.com/v1/chat/completions", captured["url"])
        self.assertEqual("nvidia/test-nemotron", captured["payload"]["model"])
        self.assertEqual(2048, captured["payload"]["max_tokens"])
        self.assertEqual({"approved": True}, result["json"])
        self.assertEqual(16, result["usage"]["total_tokens"])
        self.assertNotIn("test-secret", json.dumps(result))

    def test_external_context_requires_explicit_provider_opt_in(self):
        provider = NemotronProvider(self.config, opener=lambda *a, **k: self.fail("network must not run"))
        with self.assertRaises(NemotronError) as caught:
            provider.generate([{"role": "user", "content": "x"}], approved_external_context=True)
        self.assertEqual("privacy_policy_denied", caught.exception.code)

    def test_prompt_and_output_budgets_are_enforced(self):
        provider = NemotronProvider(self.config, opener=lambda *a, **k: self.fail("network must not run"))
        with self.assertRaises(NemotronError):
            provider.generate([{"role": "user", "content": "x" * 60001}])
        with self.assertRaises(ValueError):
            provider.generate([{"role": "user", "content": "x"}], max_output_tokens=2049)

    def test_non_object_json_is_rejected(self):
        provider = NemotronProvider(self.config, opener=lambda *a, **k: FakeResponse(
            {"choices": [{"message": {"content": "[1,2,3]"}, "finish_reason": "stop"}]}
        ))
        with self.assertRaises(NemotronError) as caught:
            provider.generate([{"role": "user", "content": "json"}])
        self.assertEqual("invalid_response", caught.exception.code)

    def test_tool_calls_are_returned_as_proposals_not_executed(self):
        called = []
        def opener(request, timeout):
            return FakeResponse({"choices": [{"message": {"content": "{}", "tool_calls": [
                {"id": "call-1", "type": "function", "function": {"name": "patch.propose", "arguments": "{}"}}
            ]}, "finish_reason": "tool_calls"}]})
        result = NemotronProvider(self.config, opener=opener).generate(
            [{"role": "user", "content": "propose a tool"}]
        )
        self.assertEqual("patch.propose", result["tool_calls"][0]["function"]["name"])
        self.assertEqual([], called)


    def test_capability_probe_checks_the_selected_model_and_tool_calling(self):
        responses = iter([
            FakeResponse({"data": [{"id": "nvidia/test-nemotron"}]}),
            FakeResponse({"choices": [{"message": {"content": '{"ready":true}'}, "finish_reason": "stop"}]}),
            FakeResponse({"choices": [{"message": {"content": None, "tool_calls": [
                {"type": "function", "function": {"name": "report_capability", "arguments": '{"ready":true}'}}
            ]}, "finish_reason": "tool_calls"}]}),
        ])
        provider = NemotronProvider(self.config, opener=lambda *args, **kwargs: next(responses))
        capabilities = provider.probe_capabilities()
        self.assertTrue(capabilities["available"])
        self.assertTrue(capabilities["structured_output"])
        self.assertTrue(capabilities["tool_calling"])
        self.assertFalse(capabilities["vision"])

    def test_probe_checks_exact_model_id(self):
        provider = NemotronProvider(self.config, opener=lambda *a, **k: FakeResponse(
            {"data": [{"id": "other-model"}, {"id": "nvidia/test-nemotron"}]}
        ))
        self.assertTrue(provider.probe()["available"])


