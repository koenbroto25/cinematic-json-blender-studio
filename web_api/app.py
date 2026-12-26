from __future__ import annotations

import base64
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

MAX_MANIFEST_BYTES = 2 * 1024 * 1024
MAX_ASSET_SCENES_BYTES = 1024 * 1024
MAX_SUBMISSION_BYTES = MAX_MANIFEST_BYTES + MAX_ASSET_SCENES_BYTES + 64 * 1024


def create_app(*, workspace: Path | None = None, username: str | None = None, password: str | None = None) -> FastAPI:
    root = Path(workspace or os.getenv("CINEMATIC_WORKSPACE", "./.cinematic-cloud")).resolve()
    expected_username = username if username is not None else os.getenv("CINEMATIC_USERNAME", "")
    expected_password = password if password is not None else os.getenv("CINEMATIC_PASSWORD", "")
    app = FastAPI(title="Cinematic Studio Production API", version="0.1.0", docs_url=None, redoc_url=None)
    app.state.workspace = root
    app.state.job_store = JobStore(root)

    def require_auth(authorization: str | None) -> None:
        if not expected_username or not expected_password:
            raise HTTPException(status_code=503, detail="Private login is not configured: set CINEMATIC_USERNAME and CINEMATIC_PASSWORD")
        challenge = {"WWW-Authenticate": "Basic realm=\"Cinematic Studio\""}
        if not authorization or not authorization.startswith("Basic "):
            raise HTTPException(status_code=401, detail="Username and password required", headers=challenge)
        try:
            decoded = base64.b64decode(authorization.removeprefix("Basic "), validate=True).decode("utf-8")
            supplied_username, separator, supplied_password = decoded.partition(":")
        except (ValueError, UnicodeDecodeError):
            supplied_username, separator, supplied_password = "", "", ""
        valid = bool(separator) and hmac.compare_digest(supplied_username.encode("utf-8"), expected_username.encode("utf-8")) and hmac.compare_digest(supplied_password.encode("utf-8"), expected_password.encode("utf-8"))
        if not valid:
            raise HTTPException(status_code=401, detail="Invalid username or password", headers=challenge)

    @app.get("/api/auth/check")
    def auth_check(authorization: str | None = Header(default=None)) -> dict[str, bool]:
        require_auth(authorization)
        return {"authenticated": True}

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

    @app.get("/api/projects/{project_id}/assets")
    def list_project_assets(project_id: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_auth(authorization)
        if not __import__("re").fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", project_id) or project_id in {".", ".."}:
            raise HTTPException(status_code=404, detail="Project not found")
        from cinematic_studio.assets.catalog import AssetCatalog
        projects_root = (root / "projects").resolve()
        try:
            projects_root.relative_to(root.resolve())
        except ValueError:
            raise HTTPException(status_code=422, detail="Project workspace root must remain inside the configured workspace") from None
        project_root = (projects_root / project_id).resolve()
        try:
            project_root.relative_to(projects_root)
            catalog = AssetCatalog(project_root, project_id)
            catalog_items = catalog.search()
            manifest = json.loads(catalog.manifest_path.read_text(encoding="utf-8")) if catalog.manifest_path.is_file() else {"project_id": project_id, "assets": []}
            if not isinstance(manifest, dict) or manifest.get("project_id") != project_id:
                raise ValueError("Project asset manifest belongs to a different project")
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Project asset catalog is unavailable: {exc}") from None
        installed = {
            (item.get("asset_id"), item.get("version")): item
            for item in manifest.get("assets", [])
            if isinstance(item, dict)
        }
        assets = []
        accepted_licences = {"verified", "user_supplied", "not_applicable"}
        supported_formats = {"blend", "glb", "gltf", "fbx", "obj"}
        for item in catalog_items:
            if item.get("installed_status") != "installed":
                continue
            if item.get("license", {}).get("status") not in accepted_licences:
                continue
            binding = installed.get((item.get("asset_id"), item.get("version")))
            if not binding or not isinstance(binding.get("sha256"), str):
                continue
            supported_files = [
                {"filename": file["filename"], "format": file["format"]}
                for file in item.get("files", [])
                if file.get("format") in supported_formats
            ]
            if not supported_files:
                continue
            assets.append({
                "asset_id": item["asset_id"], "version": item["version"],
                "title": item["title"], "category": item["category"],
                "license_status": item["license"]["status"],
                "sha256": binding["sha256"], "files": supported_files,
            })
        return {"project_id": project_id, "assets": assets}

    @app.post("/api/jobs", status_code=202)
    async def submit_job(request: Request, authorization: str | None = Header(default=None)) -> dict[str, str]:
        require_auth(authorization)
        raw = await request.body()
        if not raw or len(raw) > MAX_SUBMISSION_BYTES:
            raise HTTPException(status_code=413, detail="Production submission must be between 1 byte and 3 MiB")
        try:
            manifest = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise HTTPException(status_code=400, detail="Request body must be valid UTF-8 JSON") from None
        if not isinstance(manifest, dict):
            raise HTTPException(status_code=422, detail="Production submission root must be an object")
        asset_scenes: dict[str, dict[str, Any]] = {}
        if "production" in manifest:
            envelope = manifest
            if set(envelope) - {"production", "asset_scenes"}:
                raise HTTPException(status_code=422, detail="Submission envelope accepts only production and asset_scenes")
            manifest = envelope.get("production")
            asset_scenes = envelope.get("asset_scenes", {})
            if not isinstance(manifest, dict) or not isinstance(asset_scenes, dict):
                raise HTTPException(status_code=422, detail="production must be an object and asset_scenes must be an object keyed by Blender shot ID")
            if len(json.dumps(asset_scenes, ensure_ascii=False).encode("utf-8")) > MAX_ASSET_SCENES_BYTES:
                raise HTTPException(status_code=413, detail="Asset scene mappings must not exceed 1 MiB")
            if any(not isinstance(key, str) or not key or not isinstance(value, dict) for key, value in asset_scenes.items()):
                raise HTTPException(status_code=422, detail="Each asset_scenes entry must map a non-empty shot ID to a scene object")
        if len(json.dumps(manifest, ensure_ascii=False).encode("utf-8")) > MAX_MANIFEST_BYTES:
            raise HTTPException(status_code=413, detail="Production JSON must not exceed 2 MiB")
        validation = ProductionContract().validate(manifest)
        errors = validation["schema"] + validation["semantic"]
        if errors:
            raise HTTPException(status_code=422, detail={"message": "Production contract validation failed", "errors": errors[:30]})
        approval = manifest.get("approval", {})
        if approval.get("facts_approved") is not True or approval.get("storyboard_approved") is not True:
            raise HTTPException(status_code=409, detail="Human facts and storyboard approvals are required before rendering")
        try:
            plan = compile_production(manifest, require_approval=True)
            blender_shot_ids = {
                shot.id for scene in plan.scenes for shot in scene.shots
                if "blender" in shot.backends
            }
            unknown_shots = sorted(set(asset_scenes) - blender_shot_ids)
            if unknown_shots:
                raise ValueError(f"Asset scene mappings reference unknown or non-Blender shots: {unknown_shots}")
            if asset_scenes:
                project_id = plan.project_id
                if not isinstance(project_id, str) or not __import__("re").fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", project_id) or project_id in {".", ".."}:
                    raise ValueError("Production project_id is not a safe local workspace identifier")
                from cinematic_studio.renderers.asset_scene_composer import AssetSceneComposer
                project_root = (root / "projects" / project_id).resolve()
                projects_root = (root / "projects").resolve()
                projects_root.relative_to(root.resolve())
                project_root.relative_to(projects_root)
                composer = AssetSceneComposer(project_root)
                for shot_id, scene_spec in asset_scenes.items():
                    if scene_spec.get("project_id") != project_id:
                        raise ValueError(f"Asset scene for shot {shot_id} must belong to Production project {project_id}")
                    composer.resolve_assets(scene_spec)
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"Production or asset scene validation rejected the submission: {exc}") from None

        job_id = str(uuid.uuid4())
        incoming = root / "incoming"
        outputs = root / "outputs"
        source = incoming / f"{job_id}.json"
        output = outputs / f"{job_id}.mp4"
        asset_scene_file = root / "asset-scenes" / f"{job_id}.json"
        try:
            incoming.mkdir(parents=True, exist_ok=True)
            outputs.mkdir(parents=True, exist_ok=True)
            source.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            if asset_scenes:
                asset_scene_file.parent.mkdir(parents=True, exist_ok=True)
                asset_scene_file.write_text(json.dumps(asset_scenes, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
            app.state.job_store.enqueue(job_id, source, output, max_pending=8)
        except OverflowError:
            source.unlink(missing_ok=True)
            asset_scene_file.unlink(missing_ok=True)
            raise HTTPException(status_code=429, detail="Render queue is full; retry after a job completes") from None
        except Exception:
            source.unlink(missing_ok=True)
            asset_scene_file.unlink(missing_ok=True)
            raise HTTPException(status_code=503, detail="Render worker could not accept the job") from None
        return {"job_id": job_id, "status": "QUEUED", "status_url": f"/api/jobs/{job_id}"}

    @app.get("/api/jobs")
    def list_jobs(authorization: str | None = Header(default=None), limit: int = 20) -> dict[str, Any]:
        require_auth(authorization)
        return {"jobs": app.state.job_store.list_recent(limit=limit, admin=True)}

    @app.post("/api/jobs/{job_id}/cancel")
    def cancel_job(job_id: str, authorization: str | None = Header(default=None)) -> dict[str, str]:
        require_auth(authorization)
        try:
            uuid.UUID(job_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="Job not found") from None
        job = app.state.job_store.get(job_id)
        if job is None: raise HTTPException(status_code=404, detail="Job not found")
        status = app.state.job_store.request_cancel(job_id)
        if status is None:
            raise HTTPException(status_code=404, detail="Job not found")
        if status == "CANCELLED":
            (root / "incoming" / f"{job_id}.json").unlink(missing_ok=True)
            (root / "asset-scenes" / f"{job_id}.json").unlink(missing_ok=True)
            return {"job_id": job_id, "status": "CANCELLED"}
        if status == "CANCEL_REQUESTED":
            return {"job_id": job_id, "status": "CANCEL_REQUESTED"}
        raise HTTPException(status_code=409, detail=f"Job is already terminal; current status is {status}")

    @app.get("/api/jobs/{job_id}")
    def inspect_job(job_id: str, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        require_auth(authorization)
        try:
            uuid.UUID(job_id)
        except ValueError:
            raise HTTPException(status_code=404, detail="Job not found") from None
        queued = app.state.job_store.get(job_id)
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
            "asset_scene_count": state.get("asset_scene_count", 0),
            "asset_scene_sha256": state.get("asset_scene_sha256"),
            "report": {k: report.get(k) for k in ("backend", "frame_count", "audio_status", "human_visual_review", "release_approval") if k in report},
        }

    @app.get("/api/jobs/{job_id}/download")
    def download_job(job_id: str, authorization: str | None = Header(default=None)) -> FileResponse:
        require_auth(authorization)
        job = app.state.job_store.get(job_id)
        if job is None: raise HTTPException(status_code=404, detail="Completed video not found")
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
