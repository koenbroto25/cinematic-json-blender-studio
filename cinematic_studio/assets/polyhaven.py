"""Poly Haven CC0 asset search and consent-gated local import."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlparse

from cinematic_studio.assets.catalog import AssetCatalog, AssetCatalogError


class PolyHavenError(RuntimeError):
    pass


class PolyHavenProvider:
    API_ROOT = "https://api.polyhaven.com"
    LICENSE_URL = "https://polyhaven.com/license"
    USER_AGENT = "CinematicJSONBlenderStudio/0.1 (asset-browser)"
    ALLOWED_DOWNLOAD_SUFFIXES = (".polyhaven.org", ".polyhaven.com")
    FORMAT_PREFERENCE = ("blend", "gltf", "fbx")
    RESTRICTED_ASSET_TERMS = ("weapon", "firearm", "gun", "knife", "sword", "ammunition",
                              "explosive", "grenade", "pepper spray", "mace", "drug", "cannabis",
                              "alcohol", "tobacco", "vape")

    def __init__(self, catalog: AssetCatalog, *, opener: Any = None,
                 timeout_seconds: int = 25, max_download_bytes: int = 500 * 1024 * 1024):
        self.catalog = catalog
        self.opener = opener or urllib.request.urlopen
        self.timeout_seconds = max(5, min(int(timeout_seconds), 60))
        self.max_download_bytes = max(1024 * 1024, min(int(max_download_bytes), 500 * 1024 * 1024))

    def _open(self, url: str):
        request = urllib.request.Request(url, headers={
            "User-Agent": self.USER_AGENT,
            "Referer": "https://polyhaven.com/",
            "Accept": "application/json, application/octet-stream",
        })
        try:
            return self.opener(request, timeout=self.timeout_seconds)
        except urllib.error.HTTPError as exc:
            raise PolyHavenError(f"Poly Haven request failed with HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise PolyHavenError("Poly Haven is unavailable or the request timed out") from exc

    def _json(self, endpoint: str) -> dict[str, Any]:
        url = self.API_ROOT + endpoint
        with self._open(url) as response:
            raw = response.read(5_000_001)
        if len(raw) > 5_000_000:
            raise PolyHavenError("Poly Haven metadata response exceeded 5 MB")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise PolyHavenError("Poly Haven returned invalid JSON") from exc
        if not isinstance(payload, dict):
            raise PolyHavenError("Poly Haven response shape is invalid")
        return payload.get("data", payload)

    @classmethod
    def _is_restricted(cls, *values: Any) -> bool:
        text = " ".join(str(value) for value in values if value is not None).casefold()
        return any(term in text for term in cls.RESTRICTED_ASSET_TERMS)

    @staticmethod
    def _asset_id(value: str) -> str:
        if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,79}", value):
            raise PolyHavenError("Invalid Poly Haven asset ID")
        return value

    def search(self, query: str, *, asset_type: str = "models", limit: int = 20) -> list[dict[str, Any]]:
        query = " ".join(query.split())[:100]
        if not query:
            raise PolyHavenError("Enter an asset search term")
        if self._is_restricted(query):
            raise PolyHavenError("This asset category is not available in the asset browser")
        if asset_type not in {"models", "textures", "hdris", "all"}:
            raise PolyHavenError("Unsupported Poly Haven asset type")
        limit = max(1, min(int(limit), 30))
        params = urllib.parse.urlencode({"q": query, "type": asset_type, "limit": limit})
        data = self._json("/v2/search?" + params)
        records = data.get("results", data.get("assets", data.get("data", []))) if isinstance(data, dict) else data
        if isinstance(records, dict):
            iterable = [dict(value, id=key) for key, value in records.items() if isinstance(value, dict)]
        elif isinstance(records, list):
            iterable = records
        else:
            raise PolyHavenError("Poly Haven search result list is invalid")
        results = []
        for item in iterable[:limit]:
            if not isinstance(item, dict):
                continue
            asset_id = item.get("id") or item.get("slug")
            if not isinstance(asset_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,79}", asset_id):
                continue
            tags = item.get("tags", [])
            if self._is_restricted(item.get("name"), item.get("title"), item.get("category"), tags):
                continue
            results.append({
                "asset_id": asset_id, "title": str(item.get("name") or item.get("title") or asset_id),
                "category": str(item.get("category") or item.get("type") or asset_type),
                "asset_type": str(item.get("type") or asset_type),
                "thumbnail_url": item.get("thumbnail_url") or item.get("thumbnail"),
                "source_url": f"https://polyhaven.com/a/{asset_id}",
                "license": "CC0",
            })
        return results

    @staticmethod
    def _file_record(value: Any) -> bool:
        return isinstance(value, dict) and isinstance(value.get("url"), str) and isinstance(value.get("size"), int)

    @staticmethod
    def _safe_filename(value: str) -> str:
        value = value.replace("\\", "/")
        path = PurePosixPath(value)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
            raise PolyHavenError("Poly Haven file tree contains an unsafe path")
        return path.as_posix()

    def _select_model_file(self, files: dict[str, Any], resolution: str) -> tuple[str, dict[str, Any], list[tuple[str, dict[str, Any]]]]:
        for fmt in self.FORMAT_PREFERENCE:
            branch = files.get(fmt)
            if not isinstance(branch, dict):
                continue
            resolution_nodes = [(key, value) for key, value in branch.items() if isinstance(value, dict)]
            preferred = next(((key, value) for key, value in resolution_nodes if key.lower() == resolution.lower()), None)
            if preferred is None:
                preferred = next(((key, value) for key, value in resolution_nodes
                                  if key.lower() in {"1k", "2k", "4k", "8k"}), None)
            if preferred is None:
                continue
            resolution_name, node = preferred
            main = node.get(fmt) if isinstance(node.get(fmt), dict) else node
            if not self._file_record(main):
                continue
            include = main.get("include", {})
            included = []
            if isinstance(include, dict):
                for filename, file_data in include.items():
                    if self._file_record(file_data):
                        included.append((self._safe_filename(filename), file_data))
                    elif isinstance(file_data, dict):
                        for nested_name, nested in file_data.items():
                            if self._file_record(nested):
                                included.append((self._safe_filename(str(nested_name)), nested))
            main_name = Path(urlparse(main["url"]).path).name or f"{self.catalog.project_id}_{fmt}.{fmt}"
            return fmt, main, [(main_name, main), *included]
        raise PolyHavenError("No released Blender-compatible model file was found for this asset")

    def download_plan(self, asset_id: str, *, resolution: str = "2k") -> dict[str, Any]:
        asset_id = self._asset_id(asset_id)
        if resolution not in {"1k", "2k", "4k", "8k"}:
            raise PolyHavenError("Unsupported asset resolution")
        info = self._json("/v2/info/" + urllib.parse.quote(asset_id, safe=""))
        if self._is_restricted(info.get("name"), info.get("category"), info.get("tags", [])):
            raise PolyHavenError("This asset category is not available in the asset browser")
        files = self._json("/v2/files/" + urllib.parse.quote(asset_id, safe=""))
        fmt, main, selected = self._select_model_file(files, resolution)
        planned = []
        total = 0
        seen = set()
        for filename, item in selected:
            filename = self._safe_filename(filename)
            if filename in seen:
                continue
            seen.add(filename)
            url = item["url"]
            parsed = urlparse(url)
            if parsed.scheme != "https" or not parsed.hostname or not parsed.hostname.endswith(self.ALLOWED_DOWNLOAD_SUFFIXES):
                raise PolyHavenError("Poly Haven returned a download URL outside the approved HTTPS domains")
            size = int(item["size"])
            if size < 1 or size > self.max_download_bytes:
                raise PolyHavenError("An asset file exceeds the configured download size limit")
            total += size
            if total > self.max_download_bytes:
                raise PolyHavenError("Asset package exceeds the configured total download size")
            md5 = item.get("md5")
            if not isinstance(md5, str) or not re.fullmatch(r"[a-fA-F0-9]{32}", md5):
                raise PolyHavenError("Poly Haven file metadata is missing a valid MD5 checksum")
            ext = Path(filename).suffix.lower().lstrip(".") or fmt
            planned.append({"filename": filename, "format": ext, "url": url, "size_bytes": size, "md5": md5.lower()})
        if not planned or planned[0]["format"] not in self.FORMAT_PREFERENCE:
            raise PolyHavenError("Selected asset has no supported primary Blender model")
        return {"asset_id": asset_id, "title": str(info.get("name") or asset_id),
                "category": str(info.get("category") or "Props"), "resolution": resolution,
                "primary_format": fmt, "files": planned, "total_bytes": total,
                "source_url": f"https://polyhaven.com/a/{asset_id}", "license": "CC0"}

    def download_and_install(self, asset_id: str, *, resolution: str = "2k",
                             owner_approved: bool, approval_id: str | None = None) -> dict[str, Any]:
        if not owner_approved or not approval_id:
            raise PolyHavenError("Owner approval is required before downloading and installing an asset")
        plan = self.download_plan(asset_id, resolution=resolution)
        staging_root = self.catalog.catalog_dir / "downloads"
        staging_root.mkdir(parents=True, exist_ok=True)
        temporary = Path(tempfile.mkdtemp(prefix="polyhaven-", dir=staging_root))
        metadata_files = []
        downloaded_total = 0
        try:
            for item in plan["files"]:
                target = temporary.joinpath(*PurePosixPath(item["filename"]).parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                parsed = urlparse(item["url"])
                if parsed.scheme != "https" or not parsed.hostname or not parsed.hostname.endswith(self.ALLOWED_DOWNLOAD_SUFFIXES):
                    raise PolyHavenError("Download URL failed the HTTPS host allowlist")
                md5 = hashlib.md5()
                sha256 = hashlib.sha256()
                received = 0
                with self._open(item["url"]) as response, target.open("xb") as output:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        received += len(chunk)
                        downloaded_total += len(chunk)
                        if received > item["size_bytes"] or downloaded_total > self.max_download_bytes:
                            raise PolyHavenError("Downloaded asset exceeded the declared size limit")
                        md5.update(chunk)
                        sha256.update(chunk)
                        output.write(chunk)
                if received != item["size_bytes"] or md5.hexdigest().lower() != item["md5"]:
                    raise PolyHavenError("Downloaded asset failed size or MD5 integrity verification")
                metadata_files.append({"filename": item["filename"], "format": item["format"],
                                       "size_bytes": received, "sha256": sha256.hexdigest()})
            info = self._json("/v2/info/" + urllib.parse.quote(plan["asset_id"], safe=""))
            metadata = {
                "asset_id": plan["asset_id"], "version": "1.0.0",
                "category": "environment" if "environment" in plan["category"].casefold() else "prop",
                "title": plan["title"], "source_url": plan["source_url"],
                "license": {"status": "verified", "identifier": "CC0-1.0",
                            "url": self.LICENSE_URL, "evidence_ref": "polyhaven-cc0-license",
                            "attribution_text": "Asset source: Poly Haven (CC0)."},
                "files": metadata_files,
                "blender_compatibility": {"minimum_version": "4.2", "maximum_version": None, "tested_versions": []},
                "dependencies": [], "tags": [str(tag) for tag in info.get("tags", [])[:30]],
                "installed_status": "catalogued",
            }
            existing = next((item for item in self.catalog.search()
                             if item["asset_id"] == metadata["asset_id"] and item["version"] == metadata["version"]), None)
            if existing:
                if existing["files"] != metadata["files"]:
                    raise PolyHavenError("A different file version already exists in the local catalog")
            else:
                self.catalog.add(metadata)
            staged = self.catalog.stage_install(plan["asset_id"], "1.0.0", temporary,
                                                owner_approved=True, approval_id=approval_id + ":stage")
            installed = self.catalog.install_staged(plan["asset_id"], "1.0.0",
                                                    owner_approved=True, approval_id=approval_id + ":install")
            return {"plan": plan, "staged": staged, "installed": installed,
                    "source": "Poly Haven", "license": "CC0"}
        except (AssetCatalogError, OSError) as exc:
            raise PolyHavenError(str(exc)) from exc
        finally:
            shutil.rmtree(temporary, ignore_errors=True)
