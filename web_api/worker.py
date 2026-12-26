from __future__ import annotations

import os
import json
import re
import signal
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from cinematic_studio.renderers.orchestrator import ProductionOrchestrator
from cinematic_studio.core.process import ProcessCancelled
from web_api.job_store import JobStore

stopping = False


def stop(_signum, _frame):
    global stopping
    stopping = True


def execute_job(job_store: JobStore, job_workspace: Path, job: dict, worker_id: str | None = None) -> None:
    job_id = job["job_id"]
    worker_id = worker_id or job.get("worker_id") or "legacy-worker"
    heartbeat_stop = threading.Event()
    cancellation_event = threading.Event()
    lease_lost_event = threading.Event()
    api_cancel_event = threading.Event()

    def keep_lease_alive() -> None:
        retry_delay = 1
        while not heartbeat_stop.wait(2):
            try:
                if not job_store.heartbeat(job_id, worker_id):
                    lease_lost_event.set()
                    cancellation_event.set()
                    print(f"lease ownership lost for job {job_id}; cancelling active render for job {job_id}", flush=True)
                    return
                retry_delay = 1
                if job_store.cancel_requested(job_id, worker_id):
                    api_cancel_event.set()
                    cancellation_event.set()
                    print(f"API cancellation requested for job {job_id}; stopping active render", flush=True)
                    return
            except sqlite3.OperationalError as exc:
                # SQLite may briefly reject a heartbeat while another transaction
                # holds the write lock. Keep retrying with a bounded delay rather
                # than silently letting the lease expire on the first transient.
                print(
                    f"temporary SQLite heartbeat failure for job {job_id}: {exc}; retry in {retry_delay}s",
                    flush=True,
                )
                if heartbeat_stop.wait(retry_delay):
                    return
                retry_delay = min(retry_delay * 2, 5)

    heartbeat_thread = threading.Thread(
        target=keep_lease_alive, name=f"heartbeat-{job_id}", daemon=True
    )
    heartbeat_thread.start()
    state_path = job_workspace / "jobs" / job_id / "job.json"
    try:
        # Construction is inside the protected lifecycle so even constructor
        # failures stop and join the heartbeat thread and terminalize the claim.
        orchestrator = ProductionOrchestrator(job_workspace)
        manifest_path = Path(job["manifest_path"])
        production = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not isinstance(production, dict):
            raise ValueError("Queued Production JSON root must be an object")
        project_meta = production.get("project", {})
        project_meta = project_meta if isinstance(project_meta, dict) else {}
        project_id = production.get("project_id") or project_meta.get("id")
        asset_scene_path = job_workspace / "asset-scenes" / f"{job_id}.json"
        asset_scenes = {}
        project_root = None
        if asset_scene_path.is_file():
            if not isinstance(project_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", project_id) or project_id in {".", ".."}:
                raise ValueError("Production JSON has an unsafe project_id for asset scene resolution")
            asset_scenes = json.loads(asset_scene_path.read_text(encoding="utf-8"))
            if not isinstance(asset_scenes, dict):
                raise ValueError("Persisted asset scene mapping must be a JSON object keyed by Blender shot ID")
            workspace_root = job_workspace.resolve()
            projects_root = (workspace_root / "projects").resolve()
            project_root = (projects_root / project_id).resolve()
            try:
                projects_root.relative_to(workspace_root)
                project_root.relative_to(projects_root)
            except ValueError as exc:
                raise ValueError("Asset project workspace escapes the configured projects directory") from exc
        orchestrator.run(
            manifest_path, Path(job["output_path"]),
            job_id=job_id, resume=state_path.is_file(),
            cancel_event=cancellation_event,
            project_root=project_root, asset_scenes=asset_scenes,
        )
        if lease_lost_event.is_set():
            return
        state = orchestrator.inspect(job_id)
        success = state.get("status") == "SUCCEEDED"
        cancelled = api_cancel_event.is_set() and not success
        job_store.finish(
            job_id, succeeded=success, cancelled=cancelled,
            error=None if success or cancelled else str(state.get("error") or "Render did not reach SUCCEEDED"),
            worker_id=worker_id,
        )
    except ProcessCancelled as exc:
        if api_cancel_event.is_set() and not lease_lost_event.is_set():
            job_store.finish(job_id, succeeded=False, cancelled=True, error=str(exc), worker_id=worker_id)
        elif not lease_lost_event.is_set():
            job_store.finish(job_id, succeeded=False, error=f"{type(exc).__name__}: {exc}", worker_id=worker_id)
    except Exception as exc:
        if api_cancel_event.is_set() and not lease_lost_event.is_set():
            job_store.finish(job_id, succeeded=False, cancelled=True, error=str(exc), worker_id=worker_id)
        elif not lease_lost_event.is_set():
            job_store.finish(job_id, succeeded=False, error=f"{type(exc).__name__}: {exc}", worker_id=worker_id)
    finally:
        heartbeat_stop.set()
        heartbeat_thread.join(timeout=12)


def main() -> None:
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    workspace = Path(os.getenv("CINEMATIC_WORKSPACE", "/var/lib/cinematic-studio")).resolve()
    store = JobStore(workspace)
    worker_id = f"worker-{uuid.uuid4().hex}"
    recovered = store.recover_running()
    recovery_stop = threading.Event()

    def recover_abandoned_leases() -> None:
        while not recovery_stop.wait(30):
            count = store.recover_running()
            if count:
                print(f"recovered stale render leases={count}", flush=True)

    recovery_thread = threading.Thread(target=recover_abandoned_leases, name="lease-recovery", daemon=True)
    recovery_thread.start()
    print(f"worker ready; id={worker_id}; recovered={recovered}", flush=True)
    while not stopping:
        job = store.claim_next(worker_id=worker_id)
        if job is None:
            time.sleep(1)
            continue
        execute_job(store, workspace, job, worker_id=worker_id)
        print(f"job {job['job_id']}: {store.get(job['job_id'])['status']}", flush=True)
    recovery_stop.set()
    recovery_thread.join(timeout=2)


if __name__ == "__main__":
    main()
