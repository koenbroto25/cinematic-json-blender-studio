"""Validation for versioned multi-agent contracts. No code execution or model calls."""
from __future__ import annotations
import json
from pathlib import Path, PurePosixPath
from typing import Any
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[2]
CONTRACT_PATH = ROOT / "schemas" / "agents" / "agent-contracts.v1.json"
REGISTRY_PATH = ROOT / "schemas" / "agents" / "agent-registry.v1.json"
FORBIDDEN_KEYS = {"code","script","python","javascript","shell","command","commands","cmd","powershell","bash","exec","eval","expression","tool_call","tool_calls","credential_value","api_key","access_token","password","secret","private_key"}
CONTRACTS = {
 "agent_registry":"agentRegistry","task_envelope":"taskEnvelope","task_dag":"taskDag",
 "toolgateway_request":"toolGatewayRequest","toolgateway_result":"toolGatewayResult",
 "agent_run_state":"agentRunState","asset_metadata":"assetMetadata",
 "project_asset_manifest":"projectAssetManifest","blender_scene":"blenderScene",
 "nemotron_profile":"nemotronProfile","inference_request":"inferenceRequest","inference_response":"inferenceResponse","model_registry":"modelRegistry",
 "patch_artifact":"patchArtifact","asset_install_result":"assetInstallResult","evidence_report":"evidenceReport"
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

    def validate_tool_request(self, payload: Any) -> dict[str, Any]:
        result = self.validate("toolgateway_request", payload)
        if not result["valid"]:
            return result
        registry = self.load_agent_registry()
        agent = next((item for item in registry["agents"] if item["agent_id"] == payload["agent_id"]), None)
        if agent is None:
            result["errors"].append("agent_id: not registered")
        elif payload["operation"] not in agent["allowed_operations"]:
            result["errors"].append(f"operation: {payload['agent_id']} cannot use {payload['operation']}")
        for path in payload["workspace_scope"]["relative_paths"]:
            if not _safe_relative_path(path):
                result["errors"].append(f"workspace_scope: unsafe path {path!r}")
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
