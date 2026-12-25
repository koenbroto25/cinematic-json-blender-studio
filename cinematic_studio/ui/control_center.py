"""Application service facade for the Agent Control Center."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from cinematic_studio.ai.agent_contracts import AgentContractValidator
from cinematic_studio.ai.nemotron import NemotronConfig, NemotronProvider
from cinematic_studio.ai.orchestrator import MissionOrchestrator
from cinematic_studio.assets.catalog import AssetCatalog


class ControlCenterError(RuntimeError):
    pass


class ControlCenterService:
    """Read real durable state and expose explicit mission/asset actions."""

    def __init__(self, project_root: Path):
        self.root = Path(project_root).resolve()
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

    def dispatch_ready(self, mission_id: str) -> dict[str, Any]:
        service = MissionOrchestrator(self.root, self._provider(), contracts=self.contracts)
        return service.dispatch_ready(mission_id)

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
