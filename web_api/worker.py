from __future__ import annotations

import os
import signal
import time
from pathlib import Path

from cinematic_studio.renderers.orchestrator import ProductionOrchestrator
from web_api.job_store import JobStore

workspace = Path(os.getenv("CINEMATIC_WORKSPACE", "/var/lib/cinematic-studio")).resolve()
store = JobStore(workspace)
stopping = False


def stop(_signum, _frame):
    global stopping
    stopping = True


signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)


def main() -> None:
    recovered = store.recover_running()
    print(f"worker ready; recovered={recovered}", flush=True)
    while not stopping:
        job = store.claim_next()
        if job is None:
            time.sleep(1)
            continue
        job_id = job["job_id"]
        try:
            ProductionOrchestrator(workspace).run(Path(job["manifest_path"]), Path(job["output_path"]), job_id=job_id)
            state = ProductionOrchestrator(workspace).inspect(job_id)
            success = state.get("status") == "SUCCEEDED"
            store.finish(job_id, succeeded=success, error=None if success else str(state.get("error") or "Render did not reach SUCCEEDED"))
        except Exception as exc:
            store.finish(job_id, succeeded=False, error=f"{type(exc).__name__}: {exc}")
        print(f"job {job_id}: {store.get(job_id)['status']}", flush=True)


if __name__ == "__main__":
    main()
