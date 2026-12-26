"""Validation for versioned multi-agent contracts. No code execution or model calls."""
from __future__ import annotations
import json
from pathlib import Path, PurePosixPath
from typing import Any
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATH = ROOT / "schemas" / "agents" / "agent-contracts.v1.json"
REGISTRY_PATH = ROOT / "schemas" / "agents" / "agent-registry.v1.json"
PERMISSION_POLICY_PATH = ROOT / "schemas" / "agents" / "permission-policy.v1.json"
FORBIDDEN_KEYS = {"code","script","python","javascript","shell","command","commands","cmd","powershell","bash","exec","eval","expression","tool_call","tool_calls","credential_value","api_key","access_token","password","secret","private_key"}
CONTRACTS = {
 "agent_registry":"agentRegistry","task_envelope":"taskEnvelope","task_dag":"taskDag",
 "toolgateway_request":"toolGatewayRequest","toolgateway_result":"toolGatewayResult",
 "agent_run_state":"agentRunState","asset_metadata":"assetMetadata",
 "project_asset_manifest":"projectAssetManifest","blender_scene":"blenderScene",
 "nemotron_profile":"nemotronProfile","inference_request":"inferenceRequest","inference_response":"inferenceResponse","model_registry":"modelRegistry",
 "patch_artifact":"patchArtifact","asset_install_result":"assetInstallResult","evidence_report":"evidenceReport","permission_policy":"permissionPolicy"
}

class AgentContractError(ValueError):
    """Unknown or invalid agent contract."""

def _forbidden_fields(value: Any, path: str = "$") -> list[str]:
    errors = []
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in FORBIDDEN_KEYS:
                errors.append(f"{path}.{key}: prohibited executable or secret field")
            errors.extend(_forbidden_fields(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors.extend(_forbidden_fields(child, f"{path}[{index}]"))
    return errors

def _safe_relative_path(value: str) -> bool:
    if not isinstance(value, str) or not value or "\\\\" in value:
        return False
    path = PurePosixPath(value)
    return bool(path.parts) and not path.is_absolute() and all(part not in {"", ".", ".."} for part in path.parts) and ":" not in path.parts[0]

class AgentContractValidator:
    """Meta-validate, schema-validate and apply R0 semantic guardrails."""
    def __init__(self, contract_path: Path | None = None, registry_path: Path | None = None):
        self.contract_path = Path(contract_path or CONTRACT_PATH).resolve()
        self.registry_path = Path(registry_path or REGISTRY_PATH).resolve()
        try:
            self.bundle = json.loads(self.contract_path.read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(self.bundle)
        except Exception as exc:
            raise AgentContractError(f"Cannot load valid agent contract bundle: {exc}") from exc
        self.definitions = self.bundle.get("$defs", {})
        for name, definition in self.definitions.items():
            if name in {"id","sha256","path"}:
                continue
            Draft202012Validator.check_schema(definition)

    def validate(self, name: str, payload: Any) -> dict[str, Any]:
        definition_name = CONTRACTS.get(name)
        if definition_name is None:
            raise AgentContractError(f"Unknown agent contract: {name}")
        definition = self.definitions.get(definition_name)
        if not isinstance(definition, dict):
            raise AgentContractError(f"Missing contract definition: {definition_name}")
        schema = {"$schema":self.bundle["$schema"],"$ref":f"#/$defs/{definition_name}","$defs":self.definitions}
        errors = [f"{'.'.join(str(p) for p in error.absolute_path) or '$'}: {error.message}" for error in Draft202012Validator(schema).iter_errors(payload)]
        if name in {"toolgateway_request","inference_request","blender_scene"}:
            errors.extend(_forbidden_fields(payload))
        if name == "task_envelope" and isinstance(payload, dict):
            for index, path in enumerate(payload.get("write_scope", [])):
                if not _safe_relative_path(path):
                    errors.append(f"write_scope[{index}]: unsafe relative path")
        if name == "project_asset_manifest" and isinstance(payload, dict):
            for index, asset in enumerate(payload.get("assets", [])):
                if isinstance(asset, dict) and not _safe_relative_path(asset.get("relative_path")):
                    errors.append(f"assets[{index}].relative_path: unsafe relative path")
        return {"valid":not errors,"contract":name,"schema_id":f"{self.bundle['$id']}#/$defs/{definition_name}","errors":errors}

    def require_valid(self, name: str, payload: Any) -> dict[str, Any]:
        result = self.validate(name, payload)
        if not result["valid"]:
            raise AgentContractError(f"{name} invalid: " + "; ".join(result["errors"]))
        return result


    def validate_agent_proposal(self, payload: Any) -> dict[str, Any]:
        """Validate untrusted Nemotron output before it can enter owner review."""
        errors: list[str] = []
        required = {"summary", "proposed_actions", "risks", "acceptance_checks", "unresolved_questions"}
        if not isinstance(payload, dict):
            return {"valid": False, "errors": ["proposal: expected one JSON object"]}
        if set(payload) != required:
            errors.append("proposal: required keys must be present with no additional keys")
        if not isinstance(payload.get("summary"), str) or not payload["summary"].strip() or len(payload["summary"]) > 4000:
            errors.append("summary: expected non-empty text up to 4000 characters")
        for field in ("proposed_actions", "risks", "acceptance_checks", "unresolved_questions"):
            value = payload.get(field)
            if not isinstance(value, list) or len(value) > 30:
                errors.append(f"{field}: expected an array with at most 30 entries")
                continue
            for index, item in enumerate(value):
                if field == "proposed_actions":
                    if not isinstance(item, (str, dict)):
                        errors.append(f"{field}[{index}]: expected text or a proposal object")
                    elif isinstance(item, str) and len(item) > 2000:
                        errors.append(f"{field}[{index}]: text exceeds 2000 characters")
                    elif isinstance(item, dict) and len(json.dumps(item, ensure_ascii=False)) > 8000:
                        errors.append(f"{field}[{index}]: proposal object exceeds 8000 characters")
                elif not isinstance(item, str) or len(item) > 2000:
                    errors.append(f"{field}[{index}]: expected text up to 2000 characters")
        try:
            errors.extend(_forbidden_fields(payload))
        except RecursionError:
            errors.append("proposal: nested structure exceeds validation depth")
        if len(json.dumps(payload, ensure_ascii=False)) > 100_000:
            errors.append("proposal: serialized output exceeds 100 KB")
        return {"valid": not errors, "errors": errors}

    def load_agent_registry(self) -> dict[str, Any]:
        try:
            registry = json.loads(self.registry_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AgentContractError(f"Cannot read agent registry: {exc}") from exc
        self.require_valid("agent_registry", registry)
        ids = [agent["agent_id"] for agent in registry["agents"]]
        if len(ids) != len(set(ids)):
            raise AgentContractError("Agent IDs must be unique")
        return registry

    def validate_dag(self, payload: Any) -> dict[str, Any]:
        result = self.validate("task_dag", payload)
        if not result["valid"] or not isinstance(payload, dict):
            return result
        tasks = payload["tasks"]
        ids = [task["task_id"] for task in tasks]
        if len(ids) != len(set(ids)):
            result["errors"].append("tasks: task_id values must be unique")
        known, graph = set(ids), {}
        for task in tasks:
            tid, deps = task["task_id"], task["depends_on"]
            if tid in deps:
                result["errors"].append(f"tasks[{tid}]: self dependency")
            for dep in deps:
                if dep not in known:
                    result["errors"].append(f"tasks[{tid}]: unknown dependency {dep}")
            graph.setdefault(tid, deps)
        visiting, visited = set(), set()
        def visit(node: str) -> None:
            if node in visiting:
                result["errors"].append(f"tasks: dependency cycle includes {node}")
                return
            if node in visited:
                return
            visiting.add(node)
            for dep in graph.get(node, []):
                if dep in graph:
                    visit(dep)
            visiting.remove(node)
            visited.add(node)
        for node in graph:
            visit(node)
        result["valid"] = not result["errors"]
        return result

    def load_permission_policy(self) -> dict[str, Any]:
        try:
            policy = json.loads(PERMISSION_POLICY_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AgentContractError(f"Cannot read permission policy: {exc}") from exc
        self.require_valid("permission_policy", policy)
        registry = self.load_agent_registry()
        roles = {agent["agent_id"]: set(agent["allowed_operations"]) for agent in registry["agents"]}
        seen = set()
        for rule in policy["operations"]:
            operation = rule["operation"]
            if operation in seen:
                raise AgentContractError(f"Duplicate permission rule: {operation}")
            seen.add(operation)
            permitted = set(rule["allowed_agent_ids"])
            if not permitted or not permitted.issubset(roles):
                raise AgentContractError(f"Permission rule has unknown/empty roles: {operation}")
            if any(operation not in roles[agent_id] for agent_id in permitted):
                raise AgentContractError(f"Permission rule exceeds agent registry: {operation}")
            registry_permitted = {agent_id for agent_id, allowed in roles.items() if operation in allowed}
            if permitted != registry_permitted:
                raise AgentContractError(f"Permission rule and role registry disagree: {operation}")
        all_operations = {operation for allowed in roles.values() for operation in allowed}
        if seen != all_operations:
            raise AgentContractError(f"Permission policy coverage mismatch: missing={sorted(all_operations-seen)}, extra={sorted(seen-all_operations)}")
        return policy

    def validate_tool_request(self, payload: Any) -> dict[str, Any]:
        result = self.validate("toolgateway_request", payload)
        if not result["valid"]:
            return result
        registry = self.load_agent_registry()
        policy = self.load_permission_policy()
        agent = next((item for item in registry["agents"] if item["agent_id"] == payload["agent_id"]), None)
        rule = next((item for item in policy["operations"] if item["operation"] == payload["operation"]), None)
        if agent is None or rule is None:
            result["errors"].append("agent_id/operation: not registered in permission policy")
            result["valid"] = False
            return result
        if payload["operation"] not in agent["allowed_operations"] or payload["agent_id"] not in rule["allowed_agent_ids"]:
            result["errors"].append(f"operation: {payload['agent_id']} is not authorized for {payload['operation']}")
        access = agent["workspace_access"]
        tier_access = {
            "read_only": {"read_only","scoped_patch","test_execution","asset_staging","mission_control","documentation_patch"},
            "scoped_patch": {"scoped_patch","documentation_patch"},
            "test_execution": {"test_execution","scoped_patch"},
            "asset_staging": {"asset_staging"},
            "orchestrator_control": {"mission_control"}
        }
        if access not in tier_access[rule["permission_tier"]]:
            result["errors"].append(f"workspace_access: {access} cannot exercise {rule['permission_tier']}")
        authorization = payload["authorization"]
        if rule["owner_approval_required"]:
            if not authorization["owner_approved"] or not authorization.get("grant_id") or not authorization.get("approved_by") or not authorization.get("approved_at"):
                result["errors"].append(f"authorization: {payload['operation']} requires an owner approval grant")
        elif authorization["owner_approved"] and not authorization.get("grant_id"):
            result["errors"].append("authorization: an owner-approved request requires a grant_id")
        requested_paths = payload["workspace_scope"]["relative_paths"]
        authorized_paths = payload["workspace_scope"]["authorized_paths"]
        for path in requested_paths + authorized_paths:
            if not _safe_relative_path(path):
                result["errors"].append(f"workspace_scope: unsafe path {path!r}")
        for requested in requested_paths:
            # Resolve path scope by path components, not string prefixes
            # (e.g. "assets-escape/file" must not match "assets").
            requested_parts = PurePosixPath(requested).parts
            if not any(
                requested_parts[:len(PurePosixPath(allowed).parts)] == PurePosixPath(allowed).parts
                for allowed in authorized_paths
            ):
                result["errors"].append(f"workspace_scope: {requested!r} is outside task-authorized paths")
        result["valid"] = not result["errors"]
        return result

    def validate_asset_metadata(self, payload: Any) -> dict[str, Any]:
        result = self.validate("asset_metadata", payload)
        if result["valid"] and payload["license"]["status"] == "verified" and not payload["license"].get("evidence_ref"):
            result["errors"].append("license.evidence_ref: verified license requires evidence")
        result["valid"] = not result["errors"]
        return result

    def validate_scene(self, payload: Any) -> dict[str, Any]:
        result = self.validate("blender_scene", payload)
        if not result["valid"]:
            return result
        bindings = [item["asset_id"] for item in payload["asset_bindings"]]
        objects = [item["object_id"] for item in payload["objects"]]
        if len(bindings) != len(set(bindings)):
            result["errors"].append("asset_bindings: duplicate asset_id")
        if len(objects) != len(set(objects)):
            result["errors"].append("objects: duplicate object_id")
        for index, obj in enumerate(payload["objects"]):
            if obj["kind"] == "asset" and obj.get("asset_id") not in set(bindings):
                result["errors"].append(f"objects[{index}].asset_id: unresolved asset binding")
        for index, anim in enumerate(payload["animations"]):
            if anim["target_object_id"] not in set(objects):
                result["errors"].append(f"animations[{index}]: unresolved target object")
            if anim["start_frame"] > anim["end_frame"]:
                result["errors"].append(f"animations[{index}]: start frame exceeds end frame")
        if payload["frame_range"]["start"] > payload["frame_range"]["end"]:
            result["errors"].append("frame_range: start exceeds end")
        if payload["camera"]["object_id"] not in set(objects):
            result["errors"].append("camera.object_id: unresolved object")
        result["valid"] = not result["errors"]
        return result
