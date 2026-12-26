"""Application service facade for the Agent Control Center."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from cinematic_studio.ai.agent_contracts import AgentContractValidator
from cinematic_studio.ai.nemotron import NemotronConfig, NemotronProvider
from cinematic_studio.ai.orchestrator import MissionOrchestrator, MissionError
from cinematic_studio.assets.catalog import AssetCatalog
from cinematic_studio.ai.tool_gateway import ToolGateway


class ControlCenterError(RuntimeError):
    pass


class ControlCenterService:
    """Read real durable state and expose explicit mission/asset actions."""

    def __init__(self, project_root: Path, *, approval_verifier: Callable[[dict[str, Any]], bool] | None = None):
        self.root = Path(project_root).resolve()
        self.approval_verifier = approval_verifier
        self.contracts = AgentContractValidator()
        try:
            project = json.loads((self.root / "project.json").read_text(encoding="utf-8"))
            self.project_id = project.get("project_id") or project.get("id")
        except (OSError, json.JSONDecodeError) as exc:
            raise ControlCenterError("Open a valid Cinematic Studio project first") from exc
        if not isinstance(self.project_id, str) or not self.project_id:
            raise ControlCenterError("Project ID is missing")
        self.registry = self.contracts.load_agent_registry()
        self.assets = AssetCatalog(self.root, self.project_id, contracts=self.contracts)

    def _provider(self) -> NemotronProvider:
        endpoint = os.environ.get("NVIDIA_NIM_ENDPOINT", "").strip()
        model_id = os.environ.get("NVIDIA_NIM_MODEL_ID", "").strip()
        if not endpoint or not model_id:
            raise ControlCenterError("Set NVIDIA_NIM_ENDPOINT and NVIDIA_NIM_MODEL_ID before dispatch")
        return NemotronProvider(NemotronConfig(
            endpoint_url=endpoint, model_id=model_id,
            credential_ref="env:NVIDIA_NIM_API_KEY",
            allow_external_context=False,
        ))

    def create_mission(self, dag: dict[str, Any], task_envelopes: list[dict[str, Any]]) -> dict[str, Any]:
        service = MissionOrchestrator(self.root, None, contracts=self.contracts)
        return service.create_mission(dag, task_envelopes)

    def probe_nemotron(self) -> dict[str, Any]:
        """Run synthetic provider checks only; no project context is sent."""
        return self._provider().probe_capabilities()

    def dispatch_ready(self, mission_id: str) -> dict[str, Any]:
        service = MissionOrchestrator(self.root, self._provider(), contracts=self.contracts)
        return service.dispatch_ready(mission_id)


    def cancel_task(self, mission_id: str, task_id: str, *, reviewer_id: str, note: str) -> dict[str, Any]:
        service = MissionOrchestrator(self.root, None, contracts=self.contracts)
        return service.cancel_task(mission_id, task_id, reviewer_id=reviewer_id, note=note)

    def mark_task_stale(self, mission_id: str, task_id: str, *, reviewer_id: str, reason: str) -> dict[str, Any]:
        service = MissionOrchestrator(self.root, None, contracts=self.contracts)
        return service.mark_task_stale(mission_id, task_id, reviewer_id=reviewer_id, reason=reason)

    def decide_task(self, mission_id: str, task_id: str, decision: str, *,
                    reviewer_id: str, note: str = "") -> dict[str, Any]:
        service = MissionOrchestrator(self.root, None, contracts=self.contracts)
        return service.decide_task(mission_id, task_id, decision, reviewer_id=reviewer_id, note=note)

    def read_patch_proposal(self, relative_path: str) -> dict[str, Any]:
        base = (self.root / ".agent-toolgateway" / "patch-proposals").resolve()
        target = (base / relative_path).resolve()
        try:
            target.relative_to(base)
        except ValueError as exc:
            raise ControlCenterError("Patch proposal path is outside the review store") from exc
        if not target.is_file() or target.suffix != ".json" or target.stat().st_size > 150_000:
            raise ControlCenterError("Patch proposal is missing or exceeds the review limit")
        try:
            return json.loads(target.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ControlCenterError("Patch proposal JSON is invalid") from exc





    def register_asset_metadata(self, metadata_path: Path) -> dict[str, Any]:
        try:
            metadata = json.loads(Path(metadata_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ControlCenterError("Asset metadata JSON could not be read") from exc
        if not isinstance(metadata, dict):
            raise ControlCenterError("Asset metadata must be a JSON object")
        try:
            return self.assets.add(metadata)
        except Exception as exc:
            raise ControlCenterError(str(exc)) from exc

    @staticmethod
    def _validate_approval(approval: dict[str, Any], action: str, resource: str) -> None:
        if (not isinstance(approval, dict) or approval.get("action") != action
                or approval.get("resource") != resource or not approval.get("owner_approved")
                or not approval.get("grant_id") or not approval.get("approved_by")
                or not approval.get("approved_at")):
            raise ControlCenterError("A scoped owner approval grant is required")

    def _verify_approval(self, approval: dict[str, Any], action: str, resource: str) -> None:
        self._validate_approval(approval, action, resource)
        if self.approval_verifier is None or not self.approval_verifier(approval):
            raise ControlCenterError("Owner approval grant was not issued by the desktop host")

    def stage_asset(self, asset_id: str, version: str, source_path: Path, *,
                    approval: dict[str, Any]) -> dict[str, Any]:
        self._verify_approval(approval, "asset.stage", f"{asset_id}:{version}")
        return self.assets.stage_install(asset_id, version, source_path,
                                          owner_approved=True, approval_id=approval["grant_id"])

    def install_staged_asset(self, asset_id: str, version: str, *,
                             approval: dict[str, Any]) -> dict[str, Any]:
        self._verify_approval(approval, "asset.install", f"{asset_id}:{version}")
        return self.assets.install_staged(asset_id, version,
                                          owner_approved=True, approval_id=approval["grant_id"])

    def _patch_lifecycle_request(self, patch_id: str, operation: str,
                                  approval: dict[str, Any]) -> dict[str, Any]:
        self._validate_approval(approval, operation, patch_id)
        if self.approval_verifier is None:
            raise ControlCenterError("Desktop owner approval verifier is not configured")
        proposal = self.read_patch_proposal(f"{patch_id}.json")
        artifact = proposal["artifact"]
        target_path = artifact["files"][0]["path"]
        original_scope = proposal.get("workspace_scope")
        original_agent = proposal.get("agent_id")
        if (not isinstance(original_scope, dict) or not isinstance(original_scope.get("authorized_paths"), list)
                or not isinstance(original_scope.get("relative_paths"), list)
                or target_path not in original_scope["relative_paths"]
                or not isinstance(original_agent, str)):
            raise ControlCenterError("Patch proposal is missing its original task scope or agent identity")
        gateway = ToolGateway(self.root, contracts=self.contracts,
                              approval_verifier=self.approval_verifier)
        request = {
            "request_id": operation.replace(".", "-") + "-" + uuid.uuid4().hex,
            "correlation_id": artifact["mission_id"], "agent_id": original_agent,
            "operation": operation,
            "workspace_scope": original_scope,
            "arguments": {"patch_id": patch_id}, "requested_at": approval["approved_at"],
            "authorization": {"principal_type": "agent", "owner_approved": True,
                              "grant_id": approval["grant_id"], "approved_by": approval["approved_by"],
                              "approved_at": approval["approved_at"]},
        }
        return gateway.execute(request)

    def apply_patch(self, patch_id: str, *, approval: dict[str, Any]) -> dict[str, Any]:
        return self._patch_lifecycle_request(patch_id, "patch.apply", approval)

    def rollback_patch(self, patch_id: str, *, approval: dict[str, Any]) -> dict[str, Any]:
        return self._patch_lifecycle_request(patch_id, "patch.rollback", approval)

    def snapshot(self) -> dict[str, Any]:
        missions = []
        mission_dir = self.root / "agent-missions"
        if mission_dir.is_dir():
            for path in sorted(mission_dir.glob("*.json")):
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    if isinstance(data, dict) and isinstance(data.get("tasks"), dict):
                        missions.append({"mission_id": data.get("mission_id"), "tasks": data["tasks"],
                                         "updated_at": data.get("updated_at")})
                except (OSError, json.JSONDecodeError):
                    missions.append({"mission_id": path.stem, "invalid": True, "tasks": {}})
        runs = []
        run_dir = self.root / "agent-runs"
        if run_dir.is_dir():
            for path in sorted(run_dir.glob("*.json")):
                try:
                    runs.append(json.loads(path.read_text(encoding="utf-8")))
                except (OSError, json.JSONDecodeError):
                    runs.append({"run_id": path.stem, "state": "invalid"})
        patch_dir = self.root / ".agent-toolgateway" / "patch-proposals"
        patches = sorted(path.name for path in patch_dir.glob("*.json")) if patch_dir.is_dir() else []
        return {
            "project_id": self.project_id,
            "agents": self.registry["agents"],
            "missions": missions,
            "runs": runs,
            "assets": self.assets.search(),
            "patch_proposals": patches,
            "network_inference_configured": bool(os.environ.get("NVIDIA_NIM_ENDPOINT") and
                                                 os.environ.get("NVIDIA_NIM_MODEL_ID") and
                                                 os.environ.get("NVIDIA_NIM_API_KEY")),
            "human_approval_required": True,
        }
