"""Strict validation for immutable cloud render-worker runtime manifests.

The manifest describes an already-built image; it never builds, pulls, or deploys
that image. Digests and tool versions are explicit so a scheduler can reject
unverified worker images before dispatch.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

from cinematic_studio.cloud.contracts import CloudContractError, WorkerCapabilities, WorkerProfile

_SHA256 = re.compile(r"^sha256:[0-9a-f]{64}$")
_IMAGE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@-]{0,254}$")
_VERSION = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.+_-]{0,63}$")
_ALLOWED = {
    "manifest_version", "image", "image_digest", "platform", "python_version",
    "blender_version", "ffmpeg_version", "profiles", "headless", "non_root",
    "network_policy", "resource_limits", "sbom_sha256",
}


@dataclass(frozen=True, slots=True)
class WorkerRuntimeManifest:
    manifest_version: str
    image: str
    image_digest: str
    platform: str
    python_version: str
    blender_version: str
    ffmpeg_version: str
    profiles: tuple[WorkerProfile, ...]
    headless: bool
    non_root: bool
    network_policy: str
    resource_limits: Mapping[str, int]
    sbom_sha256: str

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "WorkerRuntimeManifest":
        if not isinstance(value, Mapping):
            raise CloudContractError("worker runtime manifest must be an object")
        unknown = set(value) - _ALLOWED
        missing = _ALLOWED - set(value)
        if unknown or missing:
            raise CloudContractError(
                f"worker manifest fields invalid; missing={sorted(missing)}, unknown={sorted(unknown)}"
            )
        if value["manifest_version"] != "1.0":
            raise CloudContractError("unsupported worker manifest version")
        if not isinstance(value["image"], str) or not _IMAGE.fullmatch(value["image"]):
            raise CloudContractError("image must be a bounded OCI image reference")
        for field in ("image_digest", "sbom_sha256"):
            if not isinstance(value[field], str) or not _SHA256.fullmatch(value[field]):
                raise CloudContractError(f"{field} must be a sha256 digest")
        for field in ("python_version", "blender_version", "ffmpeg_version"):
            if not isinstance(value[field], str) or not _VERSION.fullmatch(value[field]):
                raise CloudContractError(f"{field} must be a pinned version label")
        platform = value["platform"]
        if not isinstance(platform, str) or platform not in {"linux/amd64", "linux/arm64"}:
            raise CloudContractError("platform must be a supported Linux OCI platform")
        profiles_raw = value["profiles"]
        if not isinstance(profiles_raw, list) or not profiles_raw:
            raise CloudContractError("profiles must be a non-empty array")
        try:
            profiles = tuple(WorkerProfile(item) for item in profiles_raw)
        except (TypeError, ValueError) as exc:
            raise CloudContractError("profiles contains an unknown worker profile") from exc
        if len(set(profiles)) != len(profiles):
            raise CloudContractError("profiles must not contain duplicates")
        for flag in ("headless", "non_root"):
            if value[flag] is not True:
                raise CloudContractError(f"{flag} must be true for cloud workers")
        if not isinstance(value["network_policy"], str) or value["network_policy"] not in {"deny-by-default", "allowlisted-egress"}:
            raise CloudContractError("network_policy must be restrictive")
        limits = value["resource_limits"]
        required_limits = {"cpu_millis", "memory_mib", "disk_mib", "timeout_seconds"}
        if not isinstance(limits, Mapping) or set(limits) != required_limits:
            raise CloudContractError("resource_limits must define cpu_millis, memory_mib, disk_mib and timeout_seconds")
        bounds = {"cpu_millis": (100, 128000), "memory_mib": (256, 1048576),
                  "disk_mib": (256, 2097152), "timeout_seconds": (1, 86400)}
        for key, (low, high) in bounds.items():
            number = limits[key]
            if isinstance(number, bool) or not isinstance(number, int) or not low <= number <= high:
                raise CloudContractError(f"resource_limits.{key} is outside safe bounds")
        return cls(
            manifest_version="1.0", image=value["image"], image_digest=value["image_digest"],
            platform=platform, python_version=value["python_version"],
            blender_version=value["blender_version"], ffmpeg_version=value["ffmpeg_version"],
            profiles=profiles, headless=True, non_root=True, network_policy=value["network_policy"],
            resource_limits=MappingProxyType(dict(limits)), sbom_sha256=value["sbom_sha256"],
        )

    def capabilities(self, worker_id: str, *, accelerator: str | None = None) -> WorkerCapabilities:
        return WorkerCapabilities(
            worker_id=worker_id, profiles=self.profiles, blender_version=self.blender_version,
            ffmpeg_version=self.ffmpeg_version, python_version=self.python_version,
            max_concurrency=1, headless=True, accelerator=accelerator,
        )
