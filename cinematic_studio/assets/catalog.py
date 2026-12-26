"""Offline-first, licence-aware asset catalog and quarantine installer."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from cinematic_studio.ai.agent_contracts import AgentContractValidator


class AssetCatalogError(RuntimeError):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


class AssetCatalog:
    """Local metadata catalog with verified-hash staging and owner-gated install."""

    MAX_ARCHIVE_BYTES = 500 * 1024 * 1024
    MAX_FILES = 2000
    SAFE_CATEGORIES = {"environment", "character", "prop", "model", "material",
                       "texture", "animation", "audio", "font", "image"}
    RESTRICTED_TERMS = {"weapon", "weapons", "firearm", "firearms", "gun", "rifle", "pistol",
                        "shotgun", "knife", "sword", "blade", "ammunition", "explosive",
                        "grenade", "pepper", "mace", "cannabis", "alcohol", "tobacco",
                        "vape", "porn", "sexual", "adult"}

    def __init__(self, project_root: Path, project_id: str,
                 *, contracts: AgentContractValidator | None = None):
        self.root = Path(project_root).resolve()
        self.project_id = project_id
        self.contracts = contracts or AgentContractValidator()
        self.catalog_dir = self.root / "asset-catalog"
        self.staging_dir = self.root / "assets" / "quarantine"
        self.library_dir = self.root / "assets" / "library"
        for directory in (self.catalog_dir, self.staging_dir, self.library_dir):
            if directory.is_symlink():
                raise AssetCatalogError("Asset catalog storage directories cannot be symlinks")
            directory.mkdir(parents=True, exist_ok=True)
            try:
                directory.resolve().relative_to(self.root)
            except ValueError as exc:
                raise AssetCatalogError("Asset catalog storage must remain inside the project root") from exc
        manifest_dir = self.root / "manifests"
        if manifest_dir.is_symlink():
            raise AssetCatalogError("Project manifest directory cannot be a symlink")
        manifest_dir.mkdir(parents=True, exist_ok=True)
        try:
            manifest_dir.resolve().relative_to(self.root)
        except ValueError as exc:
            raise AssetCatalogError("Project manifest directory must remain inside the project root") from exc
        self.catalog_dir = self.catalog_dir.resolve()
        self.staging_dir = self.staging_dir.resolve()
        self.library_dir = self.library_dir.resolve()
        self.manifest_path = manifest_dir.resolve() / "project_assets.json"
        self.catalog_path = self.catalog_dir / "catalog.json"

    def _read_catalog(self) -> list[dict[str, Any]]:
        if not self.catalog_path.exists():
            return []
        try:
            data = json.loads(self.catalog_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("assets"), list):
                raise AssetCatalogError("Asset catalog structure is invalid")
            return data["assets"]
        except (OSError, json.JSONDecodeError) as exc:
            raise AssetCatalogError("Asset catalog cannot be read") from exc

    def _write_catalog(self, assets: list[dict[str, Any]]) -> None:
        self.catalog_dir.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(prefix=".catalog-", suffix=".tmp", dir=self.catalog_dir)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump({"version": 1, "updated_at": _now(), "assets": assets},
                          handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.catalog_path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @classmethod
    def _assert_safe_metadata(cls, metadata: dict[str, Any]) -> None:
        if not isinstance(metadata, dict):
            raise AssetCatalogError("Asset metadata must be a JSON object")
        category = str(metadata.get("category", "")).casefold()
        if category not in cls.SAFE_CATEGORIES:
            raise AssetCatalogError("This asset category is not available in the local catalog")
        files = metadata.get("files", [])
        tags = metadata.get("tags", [])
        dependencies = metadata.get("dependencies", [])
        license_data = metadata.get("license", {})
        if not isinstance(files, list):
            files = []
        if not isinstance(tags, list):
            tags = []
        if not isinstance(dependencies, list):
            dependencies = []
        if not isinstance(license_data, dict):
            license_data = {}
        text = " ".join([
            str(metadata.get("title", "")), str(metadata.get("source_url", "")),
            " ".join(str(tag) for tag in tags),
            " ".join(str(item.get("filename", "")) for item in files if isinstance(item, dict)),
            " ".join(str(item) for item in dependencies),
            str(license_data.get("attribution_text", "")),
        ]).casefold()
        terms = set(re.findall(r"[a-z0-9]+", text))
        if terms & cls.RESTRICTED_TERMS:
            raise AssetCatalogError("This asset metadata is not available in the local catalog")

    def add(self, metadata: dict[str, Any]) -> dict[str, Any]:
        self._assert_safe_metadata(metadata)
        result = self.contracts.validate_asset_metadata(metadata)
        if not result.get("valid"):
            raise AssetCatalogError("Invalid asset metadata: " + "; ".join(result.get("errors", [])))
        assets = self._read_catalog()
        if any(x["asset_id"] == metadata["asset_id"] and x["version"] == metadata["version"] for x in assets):
            raise AssetCatalogError("Asset ID and version already exist in the catalog")
        assets.append(metadata)
        self._write_catalog(assets)
        return metadata

    def search(self, query: str = "", *, category: str | None = None,
               license_status: str | None = None) -> list[dict[str, Any]]:
        terms = [term.casefold() for term in query.split() if term]
        matches = []
        for item in self._read_catalog():
            try:
                self._assert_safe_metadata(item)
            except AssetCatalogError:
                continue
            haystack = " ".join([item["title"], item["category"], *item.get("tags", [])]).casefold()
            if terms and not all(term in haystack for term in terms):
                continue
            if category and item["category"] != category:
                continue
            if license_status and item["license"]["status"] != license_status:
                continue
            matches.append(item)
        return matches

    def preview(self, asset_id: str, version: str) -> dict[str, Any]:
        item = self._get(asset_id, version)
        installed = item["installed_status"] == "installed"
        installed_files = []
        if installed:
            asset_parent = self.library_dir / asset_id
            asset_root = asset_parent / version
            if asset_parent.is_symlink() or asset_root.is_symlink():
                raise AssetCatalogError("Installed asset preview path cannot contain symlinked directories")
            for entry in item["files"]:
                candidate = asset_root / entry["filename"]
                if candidate.is_symlink():
                    raise AssetCatalogError("Installed asset preview file cannot be a symlink")
                try:
                    resolved = candidate.resolve()
                    resolved.relative_to(asset_root.resolve())
                except (OSError, ValueError) as exc:
                    raise AssetCatalogError("Installed asset preview path escapes the local asset library") from exc
                if resolved.is_file():
                    installed_files.append(str(resolved))
        return {"asset_id": asset_id, "version": version, "title": item["title"],
                "category": item["category"], "license": item["license"],
                "files": item["files"], "blender_compatibility": item["blender_compatibility"],
                "installed_status": item["installed_status"], "installed_files": installed_files,
                "offline": True}

    def _get(self, asset_id: str, version: str) -> dict[str, Any]:
        for item in self._read_catalog():
            if item["asset_id"] == asset_id and item["version"] == version:
                self._assert_safe_metadata(item)
                return item
        raise AssetCatalogError("Asset version is not present in the local catalog")

    def _update_status(self, asset_id: str, version: str, status: str) -> None:
        assets = self._read_catalog()
        found = False
        for item in assets:
            if item["asset_id"] == asset_id and item["version"] == version:
                item["installed_status"] = status
                found = True
                break
        if not found:
            raise AssetCatalogError("Asset version disappeared from the catalog")
        self._write_catalog(assets)

    @staticmethod
    def _safe_member(name: str) -> PurePosixPath:
        if "\\" in name or ":" in name:
            raise AssetCatalogError("Archive contains an unsafe path")
        path = PurePosixPath(name)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
            raise AssetCatalogError("Archive contains a path traversal entry")
        return path

    def _extract_archive(self, archive: Path, destination: Path) -> None:
        total = 0
        with zipfile.ZipFile(archive) as bundle:
            entries = bundle.infolist()
            if len(entries) > self.MAX_FILES:
                raise AssetCatalogError("Asset archive contains too many files")
            for info in entries:
                member = self._safe_member(info.filename.rstrip("/"))
                mode = (info.external_attr >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    raise AssetCatalogError("Asset archive symlinks are not allowed")
                total += info.file_size
                if total > self.MAX_ARCHIVE_BYTES:
                    raise AssetCatalogError("Expanded asset archive exceeds 500 MB")
                target = destination.joinpath(*member.parts)
                try:
                    target.resolve(strict=False).relative_to(destination.resolve())
                except ValueError as exc:
                    raise AssetCatalogError("Archive entry escapes quarantine") from exc
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(info) as source, target.open("xb") as output:
                    shutil.copyfileobj(source, output, 1024 * 1024)

    def stage_install(self, asset_id: str, version: str, source_path: Path, *,
                      owner_approved: bool, approval_id: str | None = None) -> dict[str, Any]:
        if not owner_approved or not approval_id:
            raise AssetCatalogError("Owner approval grant is required to stage an asset")
        metadata = self._get(asset_id, version)
        if metadata["license"]["status"] not in {"verified", "user_supplied", "not_applicable"}:
            raise AssetCatalogError("Asset with unknown licence cannot be staged")
        raw_source = Path(source_path).expanduser()
        if raw_source.is_symlink() or not raw_source.exists():
            raise AssetCatalogError("Asset source is missing or is a symlink")
        source = raw_source.resolve(strict=True)
        if not (source.is_file() or source.is_dir()):
            raise AssetCatalogError("Asset source must be a regular file or directory")
        stage_name = f"{asset_id}-{version}"
        destination = self.staging_dir / stage_name
        if destination.exists() or destination.is_symlink():
            raise AssetCatalogError("Asset is already staged or the quarantine path is unsafe")
        temp = Path(tempfile.mkdtemp(prefix=".asset-stage-", dir=self.staging_dir))
        try:
            if source.is_dir():
                for expected in metadata["files"]:
                    member = self._safe_member(expected["filename"])
                    source_file = source
                    for part in member.parts:
                        source_file = source_file / part
                        if source_file.is_symlink():
                            raise AssetCatalogError(f"Expected asset file contains a symlink: {expected['filename']}")
                    if not source_file.is_file():
                        raise AssetCatalogError(f"Expected asset file missing or unsafe: {expected['filename']}")
                    try:
                        source_file.resolve(strict=True).relative_to(source)
                    except ValueError as exc:
                        raise AssetCatalogError(f"Expected asset file escapes the selected folder: {expected['filename']}") from exc
                    target = temp.joinpath(*member.parts)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source_file, target)
            elif source.suffix.casefold() == ".zip":
                if source.stat().st_size > self.MAX_ARCHIVE_BYTES:
                    raise AssetCatalogError("Asset archive exceeds 500 MB")
                self._extract_archive(source, temp)
            elif len(metadata["files"]) == 1:
                expected = self._safe_member(metadata["files"][0]["filename"])
                target = temp.joinpath(*expected.parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
            else:
                raise AssetCatalogError("Multi-file asset requires a directory or ZIP archive")

            expected_names = {self._safe_member(item["filename"]).as_posix() for item in metadata["files"]}
            actual_names = {item.relative_to(temp).as_posix() for item in temp.rglob("*") if item.is_file()}
            if actual_names != expected_names:
                raise AssetCatalogError("Staged package contains missing or unexpected files")
            for expected in metadata["files"]:
                member = self._safe_member(expected["filename"])
                candidate = temp.joinpath(*member.parts)
                if candidate.is_symlink() or not candidate.is_file():
                    raise AssetCatalogError(f"Staged asset file missing: {expected['filename']}")
                if candidate.stat().st_size != expected["size_bytes"] or _sha256(candidate) != expected["sha256"]:
                    raise AssetCatalogError(f"Asset checksum or size mismatch: {expected['filename']}")
            os.replace(temp, destination)
            self._update_status(asset_id, version, "staged")
        except Exception:
            shutil.rmtree(temp, ignore_errors=True)
            raise
        return {"asset_id": asset_id, "version": version, "status": "staged",
                "quarantine_path": destination.relative_to(self.root).as_posix(),
                "approval_id": approval_id, "staged_at": _now()}

    def install_staged(self, asset_id: str, version: str, *, owner_approved: bool,
                       approval_id: str | None = None) -> dict[str, Any]:
        if not owner_approved or not approval_id:
            raise AssetCatalogError("Owner approval grant is required to install an asset")
        metadata = self._get(asset_id, version)
        source = self.staging_dir / f"{asset_id}-{version}"
        if source.is_symlink() or not source.is_dir():
            raise AssetCatalogError("Asset must be staged and checksum-verified before installation")
        for expected in metadata["files"]:
            candidate = source.joinpath(*self._safe_member(expected["filename"]).parts)
            if candidate.is_symlink() or not candidate.is_file() or _sha256(candidate) != expected["sha256"]:
                raise AssetCatalogError("Staged asset changed after verification")
        target = self.library_dir / asset_id / version
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists() or target.is_symlink():
            raise AssetCatalogError("Asset version is already installed or the destination path is unsafe")
        manifest = {"manifest_version": "1.0.0", "project_id": self.project_id,
                    "created_at": _now(), "assets": []}
        if self.manifest_path.exists():
            try:
                manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                raise AssetCatalogError("Project asset manifest is invalid") from exc
        entry = {"asset_id": asset_id, "version": version,
                 "relative_path": target.relative_to(self.root).as_posix(),
                 "sha256": hashlib.sha256("".join(x["sha256"] for x in metadata["files"]).encode()).hexdigest(),
                 "license_status": metadata["license"]["status"], "source_url": metadata["source_url"]}
        manifest["assets"] = [x for x in manifest["assets"] if not (x["asset_id"] == asset_id and x["version"] == version)]
        manifest["assets"].append(entry)
        validation = self.contracts.validate("project_asset_manifest", manifest)
        if not validation["valid"]:
            raise AssetCatalogError("Project asset manifest validation failed: " + "; ".join(validation["errors"]))
        previous_manifest = self.manifest_path.read_bytes() if self.manifest_path.is_file() else None
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        moved = False
        try:
            os.replace(source, target)
            moved = True
            fd, temporary = tempfile.mkstemp(prefix=".asset-manifest-", suffix=".tmp", dir=self.manifest_path.parent)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(manifest, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.manifest_path)
            temporary = None
            self._update_status(asset_id, version, "installed")
        except Exception:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
            if previous_manifest is None:
                self.manifest_path.unlink(missing_ok=True)
            else:
                fd, restore = tempfile.mkstemp(prefix=".asset-manifest-restore-", suffix=".tmp",
                                               dir=self.manifest_path.parent)
                try:
                    with os.fdopen(fd, "wb") as handle:
                        handle.write(previous_manifest)
                        handle.flush()
                        os.fsync(handle.fileno())
                    os.replace(restore, self.manifest_path)
                finally:
                    if os.path.exists(restore):
                        os.unlink(restore)
            if moved and target.exists() and not source.exists():
                os.replace(target, source)
            raise
        return {"asset_id": asset_id, "version": version, "status": "installed",
                "relative_path": entry["relative_path"], "approval_id": approval_id}
