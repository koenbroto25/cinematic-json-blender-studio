"""Evidence-based product acceptance report; never auto-approves release."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cinematic_studio.ai.agent_contracts import AgentContractValidator


class AcceptanceError(RuntimeError):
    pass


REQUIRED_GATES = (
    "linux_ci", "windows_ci", "live_nemotron", "blender_asset_smoke",
    "asset_license_review", "offline_project_reopen", "target_machine_benchmark",
    "visual_audio_human_review", "owner_final_acceptance",
)


class ProductAcceptance:
    """Build and verify a fail-closed acceptance ledger with hash-bound evidence."""

    def __init__(self, project_root: Path, *, contracts: AgentContractValidator | None = None):
        self.root = Path(project_root).resolve()
        self.contracts = contracts or AgentContractValidator()
        self.directory = self.root / "acceptance"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.evidence_path = self.directory / "evidence.json"

    @staticmethod
    def _sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def _load_evidence(self) -> dict[str, Any]:
        if not self.evidence_path.exists():
            return {"version": 1, "gates": {}}
        try:
            value = json.loads(self.evidence_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AcceptanceError("Acceptance evidence ledger is invalid") from exc
        if not isinstance(value, dict) or value.get("version") != 1 or not isinstance(value.get("gates"), dict):
            raise AcceptanceError("Acceptance evidence ledger has an invalid structure")
        return value

    @staticmethod
    def _validate_gate_evidence(gate: str, path: Path) -> None:
        if gate != "live_nemotron":
            return
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise AcceptanceError("Live Nemotron evidence must be a JSON capability-probe report") from exc
        if not isinstance(payload, dict):
            raise AcceptanceError("Live Nemotron evidence must be one JSON object")
        model = payload.get("model")
        capabilities = payload.get("capabilities")
        if (payload.get("status") != "ready" or payload.get("project_context_uploaded") is not False
                or not isinstance(model, dict) or model.get("available") is not True
                or not isinstance(model.get("model_id"), str) or not model["model_id"].strip()
                or not isinstance(capabilities, dict) or capabilities.get("provider_id") != "nvidia_nim"
                or capabilities.get("available") is not True
                or capabilities.get("structured_output") is not True
                or capabilities.get("tool_calling") is not True
                or capabilities.get("model_id") != model.get("model_id")):
            raise AcceptanceError("Live Nemotron evidence does not prove the required model and capabilities")
        serialized_keys = json.dumps(payload, ensure_ascii=False).casefold()
        if any(secret_key in serialized_keys for secret_key in ('"api_key"', '"authorization"', '"access_token"')):
            raise AcceptanceError("Live Nemotron evidence must not contain credentials")

    def record_evidence(self, gate: str, evidence_path: Path, *, status: str,
                        reviewer: str | None = None, note: str = "") -> dict[str, Any]:
        if gate not in REQUIRED_GATES:
            raise AcceptanceError("Unknown acceptance gate")
        if status not in {"passed", "approved"}:
            raise AcceptanceError("Evidence status must be passed or approved")
        if gate == "owner_final_acceptance" and (status != "approved" or not reviewer or not note.strip()):
            raise AcceptanceError("Final owner acceptance requires an identified reviewer and a decision note")
        path = Path(evidence_path).resolve(strict=True)
        try:
            relative = path.relative_to(self.root).as_posix()
        except ValueError as exc:
            raise AcceptanceError("Evidence file must be stored inside the project") from exc
        if not path.is_file() or path.stat().st_size > 25 * 1024 * 1024:
            raise AcceptanceError("Evidence must be a regular file no larger than 25 MB")
        self._validate_gate_evidence(gate, path)
        record = {"status": status, "evidence_ref": relative, "sha256": self._sha256(path),
                  "recorded_at": datetime.now(timezone.utc).isoformat(),
                  "reviewer": reviewer, "note": note[:2000]}
        ledger = self._load_evidence()
        ledger["gates"][gate] = record
        fd, temporary = tempfile.mkstemp(prefix=".acceptance-", suffix=".tmp", dir=self.directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(ledger, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.evidence_path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return record

    def _verified_gates(self) -> dict[str, dict[str, Any]]:
        ledger = self._load_evidence()
        verified = {}
        for gate in REQUIRED_GATES:
            record = ledger["gates"].get(gate)
            if not isinstance(record, dict):
                verified[gate] = {"status": "not_verified", "reason": "No evidence recorded"}
                continue
            try:
                path = (self.root / record["evidence_ref"]).resolve(strict=True)
                path.relative_to(self.root)
                valid_file = path.is_file() and self._sha256(path) == record["sha256"]
            except (KeyError, OSError, ValueError):
                valid_file = False
            if not valid_file:
                verified[gate] = {"status": "invalid_evidence", "reason": "Evidence file missing or hash mismatch"}
                continue
            try:
                self._validate_gate_evidence(gate, path)
            except AcceptanceError as exc:
                verified[gate] = {"status": "invalid_evidence", "reason": str(exc)}
                continue
            required_status = "approved" if gate == "owner_final_acceptance" else "passed"
            if record.get("status") != required_status:
                verified[gate] = {"status": "invalid_evidence", "reason": "Evidence status does not match gate policy"}
                continue
            if gate == "owner_final_acceptance" and (not record.get("reviewer") or not record.get("note")):
                verified[gate] = {"status": "invalid_evidence", "reason": "Owner decision metadata is missing"}
                continue
            verified[gate] = {"status": record["status"], "evidence_ref": record["evidence_ref"],
                              "sha256": record["sha256"], "reviewer": record.get("reviewer")}
        return verified

    def build_report(self) -> dict[str, Any]:
        project_file = self.root / "project.json"
        if not project_file.is_file():
            raise AcceptanceError("Acceptance report requires a valid project root")
        try:
            project = json.loads(project_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AcceptanceError("Project metadata is invalid") from exc
        contract_status = "passed"
        try:
            self.contracts.load_agent_registry()
            self.contracts.load_permission_policy()
        except Exception:
            contract_status = "failed"
        gates = self._verified_gates()
        gates["agent_contracts"] = {"status": contract_status}
        gates["nemotron_configuration"] = {
            "status": "configured" if os.environ.get("NVIDIA_NIM_ENDPOINT") and
                      os.environ.get("NVIDIA_NIM_MODEL_ID") and os.environ.get("NVIDIA_NIM_API_KEY")
                      else "not_configured",
            "note": "Configuration is not proof of a successful live inference call.",
        }
        gates["blender_binary"] = {"status": "available" if (os.environ.get("BLENDER_PATH") or shutil.which("blender"))
                                   else "not_detected"}
        gates["ffprobe_binary"] = {"status": "available" if shutil.which("ffprobe") else "not_detected"}
        completed = [gate for gate in REQUIRED_GATES if gates[gate]["status"] in {"passed", "approved"}]
        blockers = [gate for gate in REQUIRED_GATES if gate not in completed]
        return {
            "report_version": "1.0.0", "project_id": project.get("project_id") or project.get("id"),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "status": "OWNER_ACCEPTED_NOT_RELEASED" if not blockers and contract_status == "passed" else "BLOCKED",
            "completed_required_gates": completed, "blocking_gates": blockers,
            "gates": gates,
            "environment": {"platform": platform.platform(), "python": platform.python_version(),
                            "cpu_count": os.cpu_count(), "blender_path_configured": bool(os.environ.get("BLENDER_PATH")),
                            "ffmpeg_available": bool(shutil.which("ffmpeg"))},
            "final_release_approved": False,
            "note": "This report does not replace a real Blender render, live Nemotron proof, visual/audio review, or explicit owner acceptance.",
        }

    def write_report(self, output_path: Path) -> dict[str, Any]:
        report = self.build_report()
        output = Path(output_path).resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".acceptance-report-", suffix=".tmp", dir=output.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(report, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, output)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
        return report
