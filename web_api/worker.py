from __future__ import annotations

import os
import signal
import time
from pathlib import Path

from cinematic_studio.renderers.orchestrator import ProductionOrchestrator
from web_api.job_store import JobStore

stopping = False


def stop(_signum, _frame):
    global stopping
    stopping = True


def execute_job(job_store: JobStore, job_workspace: Path, job: dict) -> None:
    job_id = job["job_id"]
    orchestrator = ProductionOrchestrator(job_workspace)
    state_path = job_workspace / "jobs" / job_id / "job.json"
    try:
        orchestrator.run(
            Path(job["manifest_path"]), Path(job["output_path"]),
            job_id=job_id, resume=state_path.is_file(),
        )
        state = orchestrator.inspect(job_id)
        success = state.get("status") == "SUCCEEDED"
        job_store.finish(job_id, succeeded=success, error=None if success else str(state.get("error") or "Render did not reach SUCCEEDED"))
    except Exception as exc:
        job_store.finish(job_id, succeeded=False, error=f"{type(exc).__name__}: {exc}")


def main() -> None:
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    workspace = Path(os.getenv("CINEMATIC_WORKSPACE", "/var/lib/cinematic-studio")).resolve()
    store = JobStore(workspace)
    recovered = store.recover_running()
    print(f"worker ready; recovered={recovered}", flush=True)
    while not stopping:
        job = store.claim_next()
        if job is None:
            time.sleep(1)
            continue
        execute_job(store, workspace, job)
        print(f"job {job['job_id']}: {store.get(job['job_id'])['status']}", flush=True)


if __name__ == "__main__":
    main()
