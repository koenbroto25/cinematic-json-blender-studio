"""Durable orchestration for approved Production JSON renders.

The manual LLM workflow remains explicit (agent-prepare/import/decide). This
module starts after a human-approved Production JSON exists and coordinates
validation, isolated render attempts, output promotion and provenance.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from threading import Event
from cinematic_studio.core.process import ProcessCancelled

from cinematic_studio.renderers.production_runner import render_approved_production
from cinematic_studio.renderers.compiler import compile_production
from cinematic_studio.renderers.blender_worker import BlenderWorker
from cinematic_studio.renderers.svg_renderer import SVGRenderer


class OrchestrationError(RuntimeError):
    """Raised when a production job cannot safely start or resume."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def _acquire_job_lock(path: Path):
    """Acquire an OS-released advisory lock, including after forced termination."""
    handle = path.open("a+b")
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0, os.SEEK_END)
            if handle.tell() == 0:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return handle
    except OSError as exc:
        handle.close()
        raise OrchestrationError("This production job is currently running in another process") from exc


def _release_job_lock(handle) -> None:
    try:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    finally:
        handle.close()

class ProductionOrchestrator:
    """Persistent job state with isolated, retryable render attempts."""

    def __init__(self, workspace: Path):
        self.workspace = Path(workspace).resolve()
        self.jobs_dir = self.workspace / "jobs"

    def run(
        self,
        production_file: Path,
        output_file: Path,
        *,
        job_id: str | None = None,
        resume: bool = False,
        overwrite: bool = False,
        blender_path: str | None = None,
        inkscape_path: str | None = None,
        audio_path: Path | None = None,
        on_event: Callable[[dict[str, Any]], None] | None = None,
        cancel_event: Event | None = None,
        project_root: Path | None = None,
        asset_scenes: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        source = Path(production_file).resolve(strict=True)
        if not source.is_file():
            raise OrchestrationError("Production input must be a regular file")
        target = Path(output_file).resolve()
        if target.suffix.lower() != ".mp4":
            raise OrchestrationError("Final output must use the .mp4 extension")
        target.parent.mkdir(parents=True, exist_ok=True)
        source_hash = _sha256(source)
        asset_scene_payload = asset_scenes or {}
        if not isinstance(asset_scene_payload, dict):
            raise OrchestrationError("Asset scene mappings must be an object keyed by Blender shot ID")
        current_project_root = str(Path(project_root).resolve()) if project_root is not None else None
        try:
            asset_scene_bytes = json.dumps(asset_scene_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        except (TypeError, ValueError) as exc:
            raise OrchestrationError("Asset scene mapping must contain JSON-compatible data") from exc
        asset_scene_hash = hashlib.sha256(asset_scene_bytes).hexdigest() if asset_scene_payload else None
        if asset_scene_payload and project_root is None:
            raise OrchestrationError("Asset scene mappings require a project_root with installed assets")
        identifier = job_id or str(uuid.uuid4())
        if not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", identifier, re.I):
            raise OrchestrationError("job_id must be a canonical UUID")
        job_dir = (self.jobs_dir / identifier).resolve()
        try:
            job_dir.relative_to(self.jobs_dir.resolve())
        except ValueError as exc:
            raise OrchestrationError("Job path escapes orchestration workspace") from exc
        job_dir.mkdir(parents=True, exist_ok=True)
        state_path = job_dir / "job.json"
        lock_path = job_dir / ".lock"
        lock_handle = _acquire_job_lock(lock_path)

        def emit(event: str, **details: Any) -> None:
            payload = {"event": event, "job_id": identifier, "at": _now(), **details}
            if on_event:
                on_event(payload)

        try:
            state: dict[str, Any] | None = None
            if state_path.exists():
                state = json.loads(state_path.read_text(encoding="utf-8"))
            if resume:
                if not state:
                    raise OrchestrationError("Cannot resume: job state does not exist")
                if state.get("source_sha256") != source_hash:
                    raise OrchestrationError("Cannot resume: Production JSON changed since the original attempt")
                if state.get("asset_scene_sha256") != asset_scene_hash:
                    raise OrchestrationError("Cannot resume: Asset scene mapping changed since the original attempt")
                if state.get("asset_project_root") != current_project_root:
                    raise OrchestrationError("Cannot resume: Asset project workspace changed since the original attempt")
                if state.get("status") == "SUCCEEDED":
                    if not Path(state.get("output", "")).is_file():
                        raise OrchestrationError("Job says SUCCEEDED but its final output is missing")
                    return state
                overwrite = bool(state.get("overwrite", overwrite))
                if state.get("status") not in {"FAILED", "CANCELLED", "RUNNING"}:
                    raise OrchestrationError(f"Cannot resume job from state {state.get('status')!r}")
                if state.get("status") == "RUNNING" and state.get("attempts"):
                    state["attempts"][-1].update({"status": "INTERRUPTED", "finished_at": _now(), "note": "Previous process ended without a terminal checkpoint"})
                if Path(state.get("output", "")).resolve() != target:
                    raise OrchestrationError("Cannot resume: output destination differs from the original job")
                attempt = int(state.get("attempt", 0)) + 1
            else:
                if state:
                    raise OrchestrationError("Job ID already exists; use --resume for a failed/cancelled job")
                if target.exists() and not overwrite:
                    raise OrchestrationError(f"Output already exists (use --overwrite): {target}")
                attempt = 1
                state = {
                    "schema_version": 1, "job_id": identifier, "status": "PENDING",
                    "created_at": _now(), "source": str(source), "source_sha256": source_hash,
                    "output": str(target), "overwrite": bool(overwrite),
                    "asset_scene_sha256": asset_scene_hash,
                    "asset_scene_count": len(asset_scene_payload),
                    "asset_project_root": current_project_root,
                    "attempt": 0, "attempts": [],
                }

            attempt_dir = job_dir / f"attempt-{attempt:03d}"
            # A crash can occur after mkdir but before the checkpoint write.
            # Skip orphaned directories rather than reusing partial frames.
            while attempt_dir.exists():
                attempt += 1
                attempt_dir = job_dir / f"attempt-{attempt:03d}"
            attempt_dir.mkdir(parents=True)
            staged_output = attempt_dir / "final.partial.mp4"
            attempt_record = {
                "number": attempt, "status": "RUNNING", "started_at": _now(),
                "workspace": str(attempt_dir), "resume_strategy": "fresh_isolated_attempt",
            }
            state["attempt"] = attempt
            state["status"] = "RUNNING"
            state["updated_at"] = _now()
            state["attempts"].append(attempt_record)
            _atomic_json(state_path, state)
            emit("VALIDATING", source_sha256=source_hash, attempt=attempt)

            source_bytes = source.read_bytes()
            if hashlib.sha256(source_bytes).hexdigest() != source_hash:
                raise OrchestrationError("Production JSON changed after the job snapshot was hashed")
            production = json.loads(source_bytes.decode("utf-8"))
            # Compile first so schema, semantic and human-approval failures occur
            # before any renderer or external executable is started.
            plan = compile_production(production, require_approval=True)
            emit("VALIDATED", source_hash=plan.source_hash, scenes=len(plan.scenes),
                 shots=sum(len(scene.shots) for scene in plan.scenes))
            state["checkpoint"] = "VALIDATED"
            state["updated_at"] = _now()
            _atomic_json(state_path, state)

            emit("RENDERING", attempt=attempt)
            report = render_approved_production(
                production, attempt_dir / "frames", staged_output,
                blender_worker=BlenderWorker(blender_path) if blender_path else BlenderWorker(),
                svg_renderer=SVGRenderer(inkscape_path) if inkscape_path else SVGRenderer(),
                audio_path=Path(audio_path) if audio_path else None,
                project_root=Path(project_root).resolve() if project_root is not None else None,
                asset_scenes=asset_scene_payload,
                **({"cancel_event": cancel_event} if cancel_event is not None else {}),
            )
            if cancel_event is not None and cancel_event.is_set():
                raise ProcessCancelled("Worker lease lost before output promotion")
            if not staged_output.is_file() or staged_output.stat().st_size == 0:
                raise OrchestrationError("Renderer returned without a non-empty MP4")
            emit("VERIFYING", output_bytes=staged_output.stat().st_size)
            if target.exists() and not overwrite:
                raise OrchestrationError(f"Output appeared during render; refusing to overwrite: {target}")
            os.replace(staged_output, target)
            staged_manifest = staged_output.with_suffix(".render-manifest.json")
            final_manifest = target.with_suffix(".render-manifest.json")
            if staged_manifest.is_file():
                manifest_data = json.loads(staged_manifest.read_text(encoding="utf-8"))
                manifest_data["output"] = str(target)
                _atomic_json(final_manifest, manifest_data)
            report["output"] = str(target)
            report["manifest"] = str(final_manifest) if final_manifest.exists() else None
            attempt_record.update({"status": "SUCCEEDED", "finished_at": _now(), "report": report})
            state.update({
                "status": "SUCCEEDED", "checkpoint": "OUTPUT_PROMOTED",
                "updated_at": _now(), "finished_at": _now(),
                "output_sha256": _sha256(target), "report": report,
            })
            _atomic_json(state_path, state)
            emit("SUCCEEDED", output=str(target), output_sha256=state["output_sha256"])
            return state
        except ProcessCancelled as exc:
            if "state" in locals() and isinstance(state, dict):
                if state.get("attempts"):
                    state["attempts"][-1].update({"status": "CANCELLED", "finished_at": _now(), "error_type": type(exc).__name__, "error": str(exc)})
                state.update({"status": "CANCELLED", "updated_at": _now(), "error": str(exc)})
                _atomic_json(state_path, state)
            emit("CANCELLED", error_type=type(exc).__name__, error=str(exc))
            raise
        except Exception as exc:
            if "state" in locals() and isinstance(state, dict):
                if state.get("attempts"):
                    state["attempts"][-1].update({
                        "status": "FAILED", "finished_at": _now(),
                        "error_type": type(exc).__name__, "error": str(exc),
                    })
                state.update({"status": "FAILED", "updated_at": _now(), "error": str(exc)})
                _atomic_json(state_path, state)
            emit("FAILED", error_type=type(exc).__name__, error=str(exc))
            raise
        finally:
            _release_job_lock(lock_handle)

    def inspect(self, job_id: str) -> dict[str, Any]:
        if not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", job_id, re.I):
            raise OrchestrationError("job_id must be a canonical UUID")
        path = self.jobs_dir / job_id / "job.json"
        if not path.is_file():
            raise OrchestrationError(f"Job not found: {job_id}")
        return json.loads(path.read_text(encoding="utf-8"))
