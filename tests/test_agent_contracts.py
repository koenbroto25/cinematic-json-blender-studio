from __future__ import annotations
import copy
import unittest
from cinematic_studio.ai.agent_contracts import AgentContractError, AgentContractValidator, CONTRACTS
CONTRACTS_FOR_TEST = tuple(CONTRACTS)

class AgentContractTests(unittest.TestCase):
    def setUp(self):
        self.v = AgentContractValidator()

    def test_all_contract_definitions_are_valid_schemas(self):
        for name in ("agent_registry","task_envelope","task_dag","toolgateway_request","toolgateway_result","agent_run_state","asset_metadata","project_asset_manifest","blender_scene","nemotron_profile","inference_request","inference_response","model_registry","patch_artifact","asset_install_result","evidence_report","permission_policy","agent_proposal"):
            self.assertTrue(self.v.validate(name, {})["schema_id"])
        schema_ids = [self.v.validate(name, {})["schema_id"] for name in CONTRACTS_FOR_TEST]
        self.assertEqual(len(schema_ids), len(set(schema_ids)))


    def test_agent_proposal_schema_rejects_executable_fields_and_extra_keys(self):
        valid = {"summary":"A bounded proposal.",
                 "proposed_actions":[{"title":"Add a test","description":"Propose a regression test."}],
                 "risks":["Review compatibility."],"acceptance_checks":["CI passes."],
                 "unresolved_questions":[]}
        self.assertTrue(self.v.validate_agent_proposal(valid)["valid"])
        unsafe = copy.deepcopy(valid)
        unsafe["proposed_actions"][0]["command"] = "not allowed"
        self.assertFalse(self.v.validate_agent_proposal(unsafe)["valid"])
        extra = copy.deepcopy(valid)
        extra["unexpected"] = True
        self.assertFalse(self.v.validate_agent_proposal(extra)["valid"])

    def test_registry_has_unique_specialist_agents(self):
        registry = self.v.load_agent_registry()
        ids = [x["agent_id"] for x in registry["agents"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("blender_engineer", ids)
        self.assertIn("python_engineer", ids)

    def test_unknown_contract_fails_closed(self):
        with self.assertRaises(AgentContractError):
            self.v.validate("unknown", {})

    def test_task_envelope_bounds_write_scope_and_work(self):
        payload = {
            "task_id":"task-1","mission_id":"mission-1","task_type":"python_implementation","assigned_agent_id":"python_engineer",
            "title":"Implement contract","objective":"Implement validation only.","depends_on":[],
            "output_contract":{"schema_id":"test.v1","version":"1.0.0"},"acceptance_criteria":["Tests pass."],
            "priority":"normal","status":"queued","write_scope":["cinematic_studio/ai"],
            "resource_budget":{"max_agent_turns":4,"max_input_tokens":4000,"max_output_tokens":2000,"max_tool_calls":10,"timeout_seconds":300},
            "created_at":"2026-12-25T12:00:00Z","correlation_id":"corr-1"
        }
        self.assertTrue(self.v.validate("task_envelope", payload)["valid"])
        payload["write_scope"] = ["../../outside.py"]
        self.assertFalse(self.v.validate("task_envelope", payload)["valid"])
        payload["write_scope"] = ["."]
        self.assertFalse(self.v.validate("task_envelope", payload)["valid"])

    def test_dag_rejects_duplicate_missing_and_cycles(self):
        payload = {"mission_id":"m1","concurrency_limit":2,"fail_fast":True,"tasks":[
            {"task_id":"a","depends_on":["b"]},{"task_id":"b","depends_on":["a"]},{"task_id":"a","depends_on":["b"]},{"task_id":"c","depends_on":["missing"]}
        ]}
        result = self.v.validate_dag(payload)
        self.assertFalse(result["valid"])
        self.assertIn("unique"," ".join(result["errors"]))
        self.assertIn("unknown dependency"," ".join(result["errors"]))
        self.assertIn("cycle"," ".join(result["errors"]))


    def test_permission_policy_has_complete_coverage_and_blocks_unapproved_asset_stage(self):
        policy = self.v.load_permission_policy()
        self.assertEqual(16,len(policy["operations"]))
        payload = {
            "request_id":"asset-stage-1","correlation_id":"mission-1","agent_id":"asset_lifecycle",
            "operation":"asset.install.stage",
            "workspace_scope":{"workspace_id":"workspace-1","relative_paths":["assets/quarantine/asset-1"],"authorized_paths":["assets/quarantine"]},
            "arguments":{"asset_id":"asset-1"},
            "authorization":{"principal_type":"agent","owner_approved":False,"grant_id":None,"approved_by":None,"approved_at":None},
            "requested_at":"2026-12-25T12:00:00Z"
        }
        denied = self.v.validate_tool_request(payload)
        self.assertFalse(denied["valid"])
        self.assertIn("requires an owner approval grant"," ".join(denied["errors"]))
        payload["authorization"] = {
            "principal_type":"agent","owner_approved":True,"grant_id":"grant-1",
            "approved_by":"project-owner","approved_at":"2026-12-25T12:01:00Z"
        }
        self.assertTrue(self.v.validate_tool_request(payload)["valid"])

    def test_tool_gateway_checks_agent_capabilities(self):
        payload = {"request_id":"r1","correlation_id":"c1","agent_id":"python_engineer","operation":"tests.run",
          "workspace_scope":{"workspace_id":"w1","relative_paths":["tests/test_agent_contracts.py"],"authorized_paths":["tests"]},"arguments":{"test_paths":["tests"]},
          "authorization":{"principal_type":"agent","owner_approved":False,"grant_id":None,"approved_by":None,"approved_at":None},
          "requested_at":"2026-12-25T12:00:00Z"}
        self.assertTrue(self.v.validate_tool_request(payload)["valid"])
        denied = copy.deepcopy(payload); denied["operation"] = "task.dispatch"
        self.assertFalse(self.v.validate_tool_request(denied)["valid"])


    def test_tool_gateway_cannot_escape_task_authorized_paths(self):
        payload = {
            "request_id":"r2","correlation_id":"c2","agent_id":"python_engineer","operation":"patch.propose",
            "workspace_scope":{"workspace_id":"w2","relative_paths":["tests/test_contract.py"],"authorized_paths":["cinematic_studio/ai"]},
            "arguments":{"patch_ref":"patch-1"},
            "authorization":{"principal_type":"agent","owner_approved":False,"grant_id":None,"approved_by":None,"approved_at":None},
            "requested_at":"2026-12-25T12:00:00Z"
        }
        result = self.v.validate_tool_request(payload)
        self.assertFalse(result["valid"])
        self.assertIn("outside task-authorized paths"," ".join(result["errors"]))

    def test_task_scope_rejects_directory_prefix_confusion(self):
        payload = {
            "request_id":"r-prefix","correlation_id":"c-prefix","agent_id":"python_engineer","operation":"patch.propose",
            "workspace_scope":{"workspace_id":"w-prefix","relative_paths":["assets-escape/payload.py"],"authorized_paths":["assets"]},
            "arguments":{"patch_ref":"patch-prefix"},
            "authorization":{"principal_type":"agent","owner_approved":False,"grant_id":None,"approved_by":None,"approved_at":None},
            "requested_at":"2026-12-25T12:00:00Z"
        }
        result = self.v.validate_tool_request(payload)
        self.assertFalse(result["valid"])
        self.assertIn("outside task-authorized paths"," ".join(result["errors"]))

    def test_task_scope_accepts_descendant_component_only(self):
        payload = {
            "request_id":"r-child","correlation_id":"c-child","agent_id":"python_engineer","operation":"patch.propose",
            "workspace_scope":{"workspace_id":"w-child","relative_paths":["assets/models/tree/model.glb"],"authorized_paths":["assets/models"]},
            "arguments":{"patch_ref":"patch-child"},
            "authorization":{"principal_type":"agent","owner_approved":False,"grant_id":None,"approved_by":None,"approved_at":None},
            "requested_at":"2026-12-25T12:00:00Z"
        }
        self.assertTrue(self.v.validate_tool_request(payload)["valid"])

    def test_tool_gateway_rejects_executable_and_secret_keys(self):
        payload = {"request_id":"r1","correlation_id":"c1","agent_id":"python_engineer","operation":"patch.propose",
          "workspace_scope":{"workspace_id":"w1","relative_paths":["cinematic_studio/ai/agent_contracts.py"],"authorized_paths":["cinematic_studio/ai"]},
          "arguments":{"script":"print(1)"},
          "authorization":{"principal_type":"agent","owner_approved":False,"grant_id":None,"approved_by":None,"approved_at":None},
          "requested_at":"2026-12-25T12:00:00Z"}
        self.assertFalse(self.v.validate_tool_request(payload)["valid"])

    def test_scene_requires_resolved_assets_and_animation_targets(self):
        payload = {"scene_version":"1.0.0","scene_id":"s1","project_id":"p1","blender_version":"5.2.5",
          "frame_rate":{"numerator":24,"denominator":1},"frame_range":{"start":1,"end":120},
          "asset_bindings":[{"asset_id":"tree-1","version":"1.0.0","sha256":"a"*64,"role":"environment"}],
          "objects":[
            {"object_id":"tree","kind":"asset","asset_id":"missing","transform":{"location":[0,0,0],"rotation":[0,0,0],"scale":[1,1,1]}},
            {"object_id":"camera-1","kind":"camera","transform":{"location":[0,-5,2],"rotation":[1.2,0,0],"scale":[1,1,1]}}],
          "animations":[{"animation_id":"walk","target_object_id":"unknown","action_id":"walk-cycle","start_frame":100,"end_frame":20}],
          "camera":{"object_id":"camera-1","movement":"static"},"lights":[],
          "render_settings":{"engine":"BLENDER_EEVEE_NEXT","resolution_x":1920,"resolution_y":1080,"fps":24}}
        result = self.v.validate_scene(payload)
        self.assertFalse(result["valid"])
        self.assertIn("unresolved"," ".join(result["errors"]))
        self.assertIn("start frame exceeds"," ".join(result["errors"]))

    def test_verified_asset_requires_license_evidence(self):
        asset = {"asset_id":"tree-1","version":"1.0.0","category":"environment","title":"Tree","source_url":"https://example.org/tree",
          "license":{"status":"verified","identifier":"CC-BY-4.0","url":"https://creativecommons.org/licenses/by/4.0/"},
          "files":[{"filename":"tree.glb","format":"glb","size_bytes":1024,"sha256":"b"*64}],
          "blender_compatibility":{"minimum_version":"5.2","tested_versions":["5.2.5"]},"dependencies":[],"tags":["tree"],
          "installed_status":"catalogued"}
        self.assertFalse(self.v.validate_asset_metadata(asset)["valid"])
        asset["license"]["evidence_ref"] = "license-source-1"
        self.assertTrue(self.v.validate_asset_metadata(asset)["valid"])

    def test_nemotron_profile_uses_secret_reference_not_secret_value(self):
        profile = {"provider_id":"nvidia_nim","profile_id":"nim-main","endpoint_url":"https://integrate.api.nvidia.com/v1/chat/completions",
          "model_id":"nvidia/model","transport":"remote_nim","credential_ref":"env:NVIDIA_API_KEY",
          "capabilities":{"structured_output":True,"tool_calling":True,"vision":False,"streaming":True},
          "limits":{"max_input_tokens":32000,"max_output_tokens":4000,"max_requests_per_minute":30},
          "privacy":{"external_context_allowed":False,"require_user_approval_for_upload":True}}
        self.assertTrue(self.v.validate("nemotron_profile",profile)["valid"])
        profile["api_key"] = "do-not-store"
        self.assertFalse(self.v.validate("nemotron_profile",profile)["valid"])


    def test_model_registry_patch_asset_install_and_evidence_contracts(self):
        model_registry = {
            "registry_version":"1.0.0",
            "providers":[{"provider_id":"nvidia_nim","display_name":"NVIDIA NIM","transport":"remote_api","enabled":True}],
            "models":[{
                "profile_id":"nim-profile","provider_id":"nvidia_nim","model_id":"nvidia/nemotron","model_version":"candidate",
                "endpoint_url":"https://integrate.api.nvidia.com/v1/chat/completions","api_version":"v1",
                "credential_ref":"env:NVIDIA_API_KEY",
                "capabilities":{"structured_output":True,"tool_calling":True,"vision":False,"streaming":True,"context_window_tokens":32000},
                "limits":{"max_output_tokens":4000,"requests_per_minute":20},"status":"unverified"
            }]
        }
        self.assertTrue(self.v.validate("model_registry",model_registry)["valid"])
        patch = {
            "patch_id":"patch-1","mission_id":"mission-1","task_id":"task-1","status":"proposed",
            "files":[{"path":"cinematic_studio/ai/new.py","before_sha256":None,"after_sha256":"a"*64}],
            "diff_sha256":"b"*64,"risk_level":"low","review_status":"pending"
        }
        self.assertTrue(self.v.validate("patch_artifact",patch)["valid"])
        install = {
            "asset_id":"tree-1","version":"1.0.0","status":"staged","archive_sha256":"c"*64,"installed_files":[],
            "compatibility_check":"not_run","license_check":"blocked","human_review_required":True
        }
        self.assertTrue(self.v.validate("asset_install_result",install)["valid"])
        evidence = {
            "mission_id":"mission-1","task_id":"task-1","generated_at":"2026-12-25T12:00:00Z",
            "patch_refs":["patch-1"],"test_results":[{"test_id":"contract-ci","status":"pass"}],
            "asset_refs":[{"asset_id":"tree-1","version":"1.0.0","sha256":"c"*64}],
            "render_refs":[],"approval_refs":[{"approval_id":"review-1","status":"pending"}],"overall_status":"partial"
        }
        self.assertTrue(self.v.validate("evidence_report",evidence)["valid"])

    def test_inference_response_preserves_provider_failure_without_silent_fallback(self):
        response = {"request_id":"r1","provider_id":"nvidia_nim","model_id":"model-x","outcome":"rate_limited","latency_ms":500,
          "usage":{"input_tokens":0,"output_tokens":0},"output":None,"error":{"code":"429","message":"rate limited"}}
        self.assertTrue(self.v.validate("inference_response",response)["valid"])

if __name__ == "__main__":
    unittest.main()
