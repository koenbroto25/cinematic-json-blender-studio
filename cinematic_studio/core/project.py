"""Project management — W1 Application Shell.

Handles project creation, open/save, asset library, and local project lifecycle.
All project files live on the local filesystem. No database.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class ProjectError(Exception):
    pass


class Project:
    """Represents a local cinematic project."""

    def __init__(self, root: Path, project_id: str | None = None):
        self.root = root.resolve()
        self.project_id = project_id or str(uuid.uuid4())
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.modified_at = self.created_at

    @property
    def project_json_path(self) -> Path:
        return self.root / "project.json"

    @property
    def blueprint_dir(self) -> Path:
        return self.root / "blueprint"

    @property
    def sources_dir(self) -> Path:
        return self.root / "sources"

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"

    @property
    def renders_dir(self) -> Path:
        return self.root / "renders"

    @property
    def manifests_dir(self) -> Path:
        return self.root / "manifests"

    @property
    def reports_dir(self) -> Path:
        return self.root / "reports"

    def exists(self) -> bool:
        return self.root.exists() and self.project_json_path.exists()

    def create(self) -> None:
        if self.exists():
            raise ProjectError(f"Project already exists at {self.root}")
        self.root.mkdir(parents=True, exist_ok=True)
        for sub in [
            "blueprint/schemas",
            "blueprint/approved",
            "sources/prompts",
            "sources/references",
            "sources/data",
            "assets/imported",
            "assets/derived",
            "assets/fonts",
            "assets/audio",
            "renders/blender",
            "renders/graphics_2d",
            "renders/composites",
            "renders/previews",
            "renders/final",
            "manifests",
            "reports",
        ]:
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        manifest = {
            "id": self.project_id,
            "title": self.project_id,
            "created_at": self.created_at,
            "modified_at": self.modified_at,
            "style": "hybrid_2d_3d_cinematic",
            "production_direction": {
                "schema_version": "1.0.0",
                "production_type": "hybrid_2d_3d",
                "style_id": "hybrid_data_storytelling",
                "format_id": "landscape_1080p_24",
                "approval_status": "NOT_APPROVED",
            },
            "repository_url": None,
        }
        self.project_json_path.write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
        self._write_manifest("sources.json", {"sources": []})
        self._write_manifest("assets.json", {"assets": []})
        self._write_manifest("licenses.json", {"licenses": []})
        self._write_manifest("ai_runs.json", {"ai_runs": []})
        self._write_manifest("render_jobs.json", {"render_jobs": []})
        self._write_manifest("checksums.json", {"checksums": []})

    def load(self) -> dict[str, Any]:
        if not self.exists():
            raise ProjectError(f"Project not found at {self.root}")
        return json.loads(self.project_json_path.read_text(encoding="utf-8"))

    def save(self, data: dict[str, Any]) -> None:
        if not self.exists():
            raise ProjectError(f"Project not found at {self.root}")
        data["modified_at"] = datetime.now(timezone.utc).isoformat()
        self.project_json_path.write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )
        self.modified_at = data["modified_at"]

    def _write_manifest(self, name: str, data: dict[str, Any]) -> None:
        (self.manifests_dir / name).write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )

    def set_production_direction(
        self, *, production_type: str, style_id: str, format_id: str
    ) -> dict[str, Any]:
        """Persist a validated production profile without granting approval."""
        if not self.exists():
            raise ProjectError(f"Project not found at {self.root}")
        from cinematic_studio.ai.standards import load_standards

        standards = load_standards()
        types = [item for item in standards["production_types"]["types"] if item.get("id") == production_type]
        styles = [item for item in standards["styles"]["profiles"] if item.get("id") == style_id]
        formats = [item for item in standards["formats"]["formats"] if item.get("id") == format_id]
        if len(types) != 1 or len(styles) != 1 or len(formats) != 1:
            raise ProjectError("Unknown or ambiguous production type, style, or output format")
        if styles[0].get("kind") not in types[0].get("compatible_style_kinds", []):
            raise ProjectError(f"Incompatible production type/style: {production_type} + {style_id}")
        selection = {
            "schema_version": "1.0.0",
            "production_type": production_type,
            "style_id": style_id,
            "format_id": format_id,
            "approval_status": "NOT_APPROVED",
        }
        data = self.load()
        data["production_direction"] = selection
        self.save(data)
        return selection

    def set_repository_url(self, url: str) -> None:
        """Record a user-supplied repository URL reference."""
        if not self.exists():
            raise ProjectError(f"Project not found at {self.root}")
        data = self.load()
        data["repository_url"] = url
        data["modified_at"] = datetime.now(timezone.utc).isoformat()
        self.project_json_path.write_text(
            json.dumps(data, indent=2), encoding="utf-8"
        )
        self.modified_at = data["modified_at"]

    def add_render_job(self, job_id: str, job_type: str, status: str = "PENDING") -> None:
        """Add a render job entry to the manifest."""
        if not self.exists():
            raise ProjectError(f"Project not found at {self.root}")
        manifest = json.loads(
            (self.manifests_dir / "render_jobs.json").read_text(encoding="utf-8")
        )
        manifest["render_jobs"].append(
            {
                "id": job_id,
                "type": job_type,
                "status": status,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "progress": 0.0,
            }
        )
        self._write_manifest("render_jobs.json", manifest)

    def update_render_job(self, job_id: str, status: str, progress: float | None = None) -> None:
        """Update render job status and progress."""
        if not self.exists():
            raise ProjectError(f"Project not found at {self.root}")
        manifest = json.loads(
            (self.manifests_dir / "render_jobs.json").read_text(encoding="utf-8")
        )
        for job in manifest.get("render_jobs", []):
            if job.get("id") == job_id:
                job["status"] = status
                job["updated_at"] = datetime.now(timezone.utc).isoformat()
                if progress is not None:
                    job["progress"] = progress
                break
        else:
            raise ProjectError(f"Render job not found: {job_id}")
        self._write_manifest("render_jobs.json", manifest)

    def add_source(self, source_id: str, kind: str, path: Path) -> str:
        """Register a source file and return its SHA256."""
        if not path.exists():
            raise ProjectError(f"Source file not found: {path}")
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        dest = self.sources_dir / path.name
        if not dest.exists():
            shutil.copy2(path, dest)
        manifest = json.loads(
            (self.manifests_dir / "sources.json").read_text(encoding="utf-8")
        )
        manifest["sources"].append(
            {
                "id": source_id,
                "kind": kind,
                "sha256": sha,
                "path": str(dest),
                "added_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        self._write_manifest("sources.json", manifest)
        return sha

    def get_source(self, source_id: str) -> dict[str, Any] | None:
        manifest = json.loads(
            (self.manifests_dir / "sources.json").read_text(encoding="utf-8")
        )
        for s in manifest.get("sources", []):
            if s.get("id") == source_id:
                return s
        return None

    def is_path_safe(self, path: Path) -> bool:
        """Reject path traversal outside project root."""
        try:
            # Join with project root first, then resolve
            target = (self.root / path).resolve()
            target.relative_to(self.root)
            return True
        except ValueError:
            return False


def create_project(root: str | Path, project_id: str | None = None) -> Project:
    proj = Project(Path(root), project_id)
    proj.create()
    return proj


def open_project(root: str | Path) -> Project:
    proj = Project(Path(root))
    if not proj.exists():
        raise ProjectError(f"Project not found at {root}")
    return proj
