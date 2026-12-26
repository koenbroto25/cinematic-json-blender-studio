from __future__ import annotations

import hmac
import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse

from cinematic_studio.core.schema import ProductionContract
from cinematic_studio.renderers.compiler import compile_production
from cinematic_studio.renderers.orchestrator import ProductionOrchestrator
from web_api.job_store import JobStore
from web_api.identity import IdentityStore

MAX_MANIFEST_BYTES = 2 * 1024 * 1024


def create_app(*, workspace: Path | None = None, api_token: str | None = None) -> FastAPI:
    root = Path(workspace or os.getenv("CINEMATIC_WORKSPACE", "./.cinematic-cloud")).resolve()
    token = api_token if api_token is not None else os.getenv("CINEMATIC_API_TOKEN", "")
    app = FastAPI(title="Cinematic Studio Production API", version="0.1.0", docs_url=None, redoc_url=None)
    app.state.workspace = root
    app.state.job_store = JobStore(root)
    app.state.identity_store = IdentityStore(root, token)

    def require_auth(authorization: str | None) -> dict[str, str]:
        if not token or len(token) < 32:
            raise HTTPException(status_code=503, detail="Production API is not configured: set a 32+ character CINEMATIC_API_TOKEN")
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Bearer token required")
        principal = app.state.identity_store.authenticate(authorization.removeprefix("Bearer "))
        if principal is None:
            raise HTTPException(status_code=401, detail="Bearer token invalid or revoked")
        return principal

    @app.get("/api/auth/me")
    def auth_me(authorization: str | None = Header(default=None)) -> dict[str, str]:
        return require_auth(authorization)

    @app.get("/api/projects")
    def list_projects(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        return {"projects": app.state.identity_store.list_projects(require_auth(authorization))}

    @app.post("/api/projects", status_code=201)
    def create_project(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
        principal = require_auth(authorization)
        try:
            return app.state.identity_store.create_project(principal["principal_id"], payload.get("name"))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from None

    @app.post("/api/admin/tokens", status_code=201)
    def issue_access_token(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, str]:
        principal = require_auth(authorization)
        if principal["role"] != "admin": raise HTTPException(status_code=403, detail="Administrator role required")
        try:
            token_value = app.state.identity_store.issue_token(payload.get("principal_id"), payload.get("role", "user"), payload.get("label", ""))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from None
        return {"principal_id": payload["principal_id"], "role": payload.get("role", "user"), "token": token_value}

    @app.post("/api/admin/tokens/revoke")
    def revoke_access_token(payload: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, bool]:
        principal = require_auth(authorization)
        if principal["role"] != "admin": raise HTTPException(status_code=403, detail="Administrator role required")
        value = payload.get("token")
        if not isinstance(value, str) or not value: raise HTTPException(status_code=422, detail="token is required")
        return {"revoked": app.state.identity_store.revoke_token(value)}

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "service": "cinematic-studio-api"}

    def probe_tool(env_name: str, default: str, version_args: list[str]) -> dict[str, Any]:
        configured = os.getenv(env_name, default)
        executable = shutil.which(configured) or (configured if Path(configured).is_file() else None)
        if not executable:
            return {"available": False, "version": None}
        try:
            result = subprocess.run([executable, *version_args], capture_output=True, text=True, timeout=5, check=False)
            first_line = (result.stdout or result.stderr).strip().splitlines()
            return {"available": result.returncode == 0, "version": first_line[0][:160] if first_line else None}
        except (OSError, subprocess.TimeoutExpired):
            return {"available": False, "version": None}

    @app.get("/api/capabilities")
    def capabilities(authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_auth(authorization)
        return {
            "blender": probe_tool("BLENDER_PATH", "blender", ["--version"]),
            "ffmpeg": probe_tool("FFMPEG_PATH", "ffmpeg", ["-version"]),
            "inkscape": probe_tool("INKSCAPE_PATH", "inkscape", ["--version"]),
            "execution_model": "single-node-single-render-worker",
            "persistent_workspace_configured": bool(root),
        }

    @app.post("/api/jobs", status_code=202)
    async def submit_job(request: Request, authorization: str | None = Header(default=None), x_project_id: str | None = Header(default=None)) -> dict[str, str]:
        principal = require_auth(authorization)
        project_id = x_project_id or ("default" if principal["role"] == "admin" else "")
        if not project_id or not app.state.identity_store.authorize_project(principal, project_id):
            raise HTTPException(status_code=404, detail="Project not found")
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

        job_id = str(uuid.uuid4())
        incoming = root / "incoming"
        outputs = root / "outputs"
        source = incoming / f"{job_id}.json"
        output = outputs / f"{job_id}.mp4"
        try:
            incoming.mkdir(parents=True, exist_ok=True)
            outputs.mkdir(parents=True, exist_ok=True)
            source.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            app.state.job_store.enqueue(job_id, source, output, owner_id=app.state.identity_store.get_project(project_id)["owner_id"], project_id=project_id, max_pending=8)
        except OverflowError:
            source.unlink(missing_ok=True)
            raise HTTPException(status_code=429, detail="Render queue is full; retry after a job completes") from None
        except Exception:
            source.unlink(missing_ok=True)
            raise HTTPException(status_code=503, detail="Render worker could not accept the job") from None
        return {"job_id": job_id, "status": "QUEUED", "status_url": f"/api/jobs/{job_id}"}

    @app.get("/api/jobs")
    def list_jobs(authorization: str | None = Header(default=None), limit: int = 20, x_project_id: str | None = Header(default=None)) -> dict[str, Any]:
        principal = require_auth(authorization)
        if (principal["role"] != "admin" and not x_project_id) or (x_project_id and not app.state.identity_store.authorize_project(principal, x_project_id)): raise HTTPException(status_code=404, detail="Project not found")
        return {"jobs": app.state.job_store.list_recent(limit=limit, owner_id=principal["principal_id"], project_id=x_project_id, admin=principal["role"] == "admin")}

    @app.post("/api/jobs/{job_id}/cancel")
    def cancel_job(job_id: str, authorization: str | None = Header(default=None), x_project_id: str | None = Header(default=None)) -> dict[str, str]:
        principal = require_auth(authorization)
        try:
            uuid.UUID(job_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="Job not found") from None
        job = app.state.job_store.get(job_id)
        if not app.state.identity_store.authorize_job(principal, job, x_project_id): raise HTTPException(status_code=404, detail="Job not found")
        status = app.state.job_store.request_cancel(job_id)
        if status is None:
            raise HTTPException(status_code=404, detail="Job not found")
        if status == "CANCELLED":
            (root / "incoming" / f"{job_id}.json").unlink(missing_ok=True)
            return {"job_id": job_id, "status": "CANCELLED"}
        if status == "CANCEL_REQUESTED":
            return {"job_id": job_id, "status": "CANCEL_REQUESTED"}
        raise HTTPException(status_code=409, detail=f"Job is already terminal; current status is {status}")

    @app.get("/api/jobs/{job_id}")
    def inspect_job(job_id: str, authorization: str | None = Header(default=None), x_project_id: str | None = Header(default=None)) -> dict[str, Any]:
        principal = require_auth(authorization)
        try:
            uuid.UUID(job_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="Job not found") from None
        queued = app.state.job_store.get(job_id)
        if not app.state.identity_store.authorize_job(principal, queued, x_project_id): raise HTTPException(status_code=404, detail="Job not found")
        if queued is None:
            raise HTTPException(status_code=404, detail="Job not found")
        if queued["status"] in ("QUEUED", "RUNNING"):
            visible_status = "CANCEL_REQUESTED" if queued.get("cancel_requested") else queued["status"]
            return {"job_id": job_id, "status": visible_status, "attempts": queued["attempts"]}
        state_path = root / "jobs" / job_id / "job.json"
        if not state_path.is_file():
            return {"job_id": job_id, "status": queued["status"], "error": queued["error"], "attempts": queued["attempts"]}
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
    def download_job(job_id: str, authorization: str | None = Header(default=None), x_project_id: str | None = Header(default=None)) -> FileResponse:
        principal = require_auth(authorization)
        job = app.state.job_store.get(job_id)
        if not app.state.identity_store.authorize_job(principal, job, x_project_id): raise HTTPException(status_code=404, detail="Completed video not found")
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
