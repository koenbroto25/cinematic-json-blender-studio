from __future__ import annotations

import hmac
import json
import os
import shutil
import uuid
from concurrent.futures import ThreadPoolExecutor
from threading import BoundedSemaphore
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from cinematic_studio.core.schema import ProductionContract
from cinematic_studio.renderers.compiler import compile_production
from cinematic_studio.renderers.orchestrator import ProductionOrchestrator

MAX_MANIFEST_BYTES = 2 * 1024 * 1024


def create_app(*, workspace: Path | None = None, api_token: str | None = None) -> FastAPI:
    root = Path(workspace or os.getenv("CINEMATIC_WORKSPACE", "./.cinematic-cloud")).resolve()
    token = api_token if api_token is not None else os.getenv("CINEMATIC_API_TOKEN", "")
    app = FastAPI(title="Cinematic Studio Production API", version="0.1.0", docs_url=None, redoc_url=None)
    app.state.workspace = root
    app.state.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="blender-render")
    app.state.render_slot = BoundedSemaphore(1)

    def require_auth(authorization: str | None) -> None:
        if not token or len(token) < 32:
            raise HTTPException(status_code=503, detail="Production API is not configured: set a 32+ character CINEMATIC_API_TOKEN")
        supplied = authorization.removeprefix("Bearer ") if authorization else ""
        if not authorization or not authorization.startswith("Bearer ") or not hmac.compare_digest(supplied, token):
            raise HTTPException(status_code=401, detail="Bearer token required")

    def run_job(job_id: str, source: Path, output: Path) -> None:
        ProductionOrchestrator(root).run(source, output, job_id=job_id)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "cinematic-studio-api"}

    @app.get("/api/capabilities")
    def capabilities(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_auth(authorization)
        return {
            "blender": shutil.which(os.getenv("BLENDER_PATH", "blender")) is not None or Path(os.getenv("BLENDER_PATH", "")).is_file(),
            "ffmpeg": shutil.which(os.getenv("FFMPEG_PATH", "ffmpeg")) is not None or Path(os.getenv("FFMPEG_PATH", "")).is_file(),
            "inkscape": shutil.which(os.getenv("INKSCAPE_PATH", "inkscape")) is not None or Path(os.getenv("INKSCAPE_PATH", "")).is_file(),
            "execution_model": "single-node-single-render-worker",
            "persistent_workspace": str(root),
        }

    @app.post("/api/jobs", status_code=202)
    async def submit_job(request: Request, authorization: str | None = Header(default=None)) -> dict[str, str]:
        require_auth(authorization)
        raw = await request.body()
        if not raw or len(raw) > MAX_MANIFEST_BYTES:
            raise HTTPException(status_code=413, detail="Production JSON must be between 1 byte and 2 MiB")
        try:
            manifest = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise HTTPException(status_code=400, detail="Request body must be valid UTF-8 JSON") from None
        if not isinstance(manifest, dict):
            raise HTTPException(status_code=422, detail="Production JSON root must be an object")
        validation = ProductionContract().validate(manifest)
        errors = validation["schema"] + validation["semantic"]
        if errors:
            raise HTTPException(status_code=422, detail={"message": "Production contract validation failed", "errors": errors[:30]})
        approval = manifest.get("approval", {})
        if approval.get("facts_approved") is not True or approval.get("storyboard_approved") is not True:
            raise HTTPException(status_code=409, detail="Human facts and storyboard approvals are required before rendering")
        try:
            compile_production(manifest, require_approval=True)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Production compilation rejected the manifest: {exc}") from None

        if not app.state.render_slot.acquire(blocking=False):
            raise HTTPException(status_code=429, detail="Render worker is busy; wait for the current job to finish")
        job_id = str(uuid.uuid4())
        incoming = root / "incoming"
        outputs = root / "outputs"
        incoming.mkdir(parents=True, exist_ok=True)
        outputs.mkdir(parents=True, exist_ok=True)
        source = incoming / f"{job_id}.json"
        source.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        output = outputs / f"{job_id}.mp4"
        try:
            future = app.state.executor.submit(run_job, job_id, source, output)
            future.add_done_callback(lambda _future: app.state.render_slot.release())
        except Exception:
            app.state.render_slot.release()
            source.unlink(missing_ok=True)
            raise HTTPException(status_code=503, detail="Render worker could not accept the job") from None
        return {"job_id": job_id, "status": "QUEUED", "status_url": f"/api/jobs/{job_id}"}

    @app.get("/api/jobs/{job_id}")
    def inspect_job(job_id: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_auth(authorization)
        try:
            uuid.UUID(job_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="Job not found") from None
        state_path = root / "jobs" / job_id / "job.json"
        if not state_path.is_file():
            if (root / "incoming" / f"{job_id}.json").is_file():
                return {"job_id": job_id, "status": "QUEUED"}
            raise HTTPException(status_code=404, detail="Job not found")
        try:
            state = ProductionOrchestrator(root).inspect(job_id)
        except Exception:
            raise HTTPException(status_code=404, detail="Job not found") from None
        report = state.get("report", {})
        return {
            "job_id": job_id,
            "status": state.get("status"),
            "created_at": state.get("created_at"),
            "updated_at": state.get("updated_at"),
            "error": state.get("error") if state.get("status") == "FAILED" else None,
            "output_sha256": state.get("output_sha256"),
            "download_url": f"/api/jobs/{job_id}/download" if state.get("status") == "SUCCEEDED" else None,
            "report": {k: report.get(k) for k in ("backend", "frame_count", "audio_status", "human_visual_review", "release_approval") if k in report},
        }

    @app.get("/api/jobs/{job_id}/download")
    def download_job(job_id: str, authorization: str | None = Header(default=None)) -> FileResponse:
        require_auth(authorization)
        try:
            uuid.UUID(job_id)
            state = ProductionOrchestrator(root).inspect(job_id)
        except Exception:
            raise HTTPException(status_code=404, detail="Completed video not found") from None
        if state.get("status") != "SUCCEEDED":
            raise HTTPException(status_code=409, detail="Video is not ready")
        output = Path(state.get("output", "")).resolve()
        expected_dir = (root / "outputs").resolve()
        if expected_dir not in output.parents or output.suffix.lower() != ".mp4" or not output.is_file():
            raise HTTPException(status_code=404, detail="Verified output file not found")
        return FileResponse(output, media_type="video/mp4", filename=f"cinematic-{job_id}.mp4")

    static_dir = Path(__file__).parent / "static"
    @app.get("/", response_class=HTMLResponse)
    def studio() -> FileResponse:
        return FileResponse(static_dir / "index.html", media_type="text/html")

    return app


app = create_app()
