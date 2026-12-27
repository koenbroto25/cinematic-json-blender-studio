"""Versioned, provider-neutral cloud job, asset, storage and worker contracts.

This module defines data contracts only. It deliberately contains no cloud SDK,
network client, credential handling, filesystem-backed cloud adapter or
provisioning logic. Adapters must implement the protocols below and preserve
these validation and lifecycle invariants.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Mapping, Protocol, Sequence, runtime_checkable
from urllib.parse import unquote, urlsplit

CONTRACT_VERSION = "1.0"
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_IDEMPOTENCY_RE = re.compile(r"^[A-Za-z0-9._:-]{16,128}$")
_BUCKET_RE = re.compile(r"^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$")


class CloudContractError(ValueError):
    """Raised when a cloud contract payload is invalid or unsafe."""


class WorkerProfile(str, Enum):
    CPU_SMALL = "cpu-small"
    CPU_STANDARD = "cpu-standard"
    CPU_MEMORY = "cpu-memory"
    GPU = "gpu"


class JobState(str, Enum):
    SUBMITTED = "SUBMITTED"
    QUEUED = "QUEUED"
    LEASED = "LEASED"
    RUNNING = "RUNNING"
    CANCEL_REQUESTED = "CANCEL_REQUESTED"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    DEAD_LETTERED = "DEAD_LETTERED"


_TERMINAL_STATES = {JobState.SUCCEEDED, JobState.CANCELLED, JobState.DEAD_LETTERED}
_ALLOWED_TRANSITIONS = {
    JobState.SUBMITTED: {JobState.QUEUED, JobState.FAILED},
    JobState.QUEUED: {JobState.LEASED, JobState.CANCELLED, JobState.FAILED},
    JobState.LEASED: {JobState.RUNNING, JobState.QUEUED, JobState.CANCEL_REQUESTED, JobState.FAILED},
    JobState.RUNNING: {JobState.SUCCEEDED, JobState.FAILED, JobState.CANCEL_REQUESTED, JobState.QUEUED},
    JobState.CANCEL_REQUESTED: {JobState.CANCELLED, JobState.FAILED},
    JobState.FAILED: {JobState.QUEUED, JobState.DEAD_LETTERED},
    JobState.SUCCEEDED: set(),
    JobState.CANCELLED: set(),
    JobState.DEAD_LETTERED: set(),
}


def _required_id(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not _ID_RE.fullmatch(value) or value in {".", ".."}:
        raise CloudContractError(f"{field_name} must be a 1-128 character safe identifier")
    return value


def _sha256(value: Any, field_name: str) -> str:
    if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
        raise CloudContractError(f"{field_name} must be a lowercase SHA-256 hex digest")
    return value


def _aware_datetime(value: Any, field_name: str) -> datetime:
    if not isinstance(value, str):
        raise CloudContractError(f"{field_name} must be an ISO-8601 timestamp string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise CloudContractError(f"{field_name} must be a valid ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise CloudContractError(f"{field_name} must include a timezone")
    return parsed.astimezone(timezone.utc)


def _reject_unknown(payload: Mapping[str, Any], allowed: set[str], label: str) -> None:
    unknown = set(payload) - allowed
    if unknown:
        raise CloudContractError(f"{label} contains unknown fields: {', '.join(sorted(unknown))}")


@dataclass(frozen=True, slots=True)
class ObjectRef:
    """Logical object reference; adapters map object:// URIs to provider objects."""

    uri: str
    sha256: str
    size_bytes: int
    content_type: str

    def __post_init__(self) -> None:
        parsed = urlsplit(self.uri)
        if parsed.scheme != "object" or not parsed.netloc or not parsed.path:
            raise CloudContractError("object URI must use object://bucket/key")
        try:
            port = parsed.port
        except ValueError as exc:
            raise CloudContractError("object URI port is invalid") from exc
        if parsed.username or parsed.password or port or parsed.query or parsed.fragment:
            raise CloudContractError("object URI must not contain credentials, ports, query or fragment")
        if not _BUCKET_RE.fullmatch(parsed.netloc):
            raise CloudContractError("object URI bucket is invalid")
        if parsed.path.startswith("//"):
            raise CloudContractError("object URI key must be a normalized relative key")
        key = parsed.path.lstrip("/")
        parts = key.split("/")
        decoded_parts = [unquote(part) for part in parts]
        if not key or "%" in key or "\\" in key or any(ord(char) < 32 for char in key) or any(part in {"", ".", ".."} for part in decoded_parts):
            raise CloudContractError("object URI key must be a normalized relative key")
        _sha256(self.sha256, "sha256")
        if isinstance(self.size_bytes, bool) or not isinstance(self.size_bytes, int) or self.size_bytes < 0:
            raise CloudContractError("size_bytes must be a non-negative integer")
        if not isinstance(self.content_type, str) or not re.fullmatch(r"[A-Za-z0-9!#$&^_.+-]+/[A-Za-z0-9!#$&^_.+-]+", self.content_type):
            raise CloudContractError("content_type must be a valid media type")

    def to_dict(self) -> dict[str, Any]:
        return {"uri": self.uri, "sha256": self.sha256, "size_bytes": self.size_bytes, "content_type": self.content_type}

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "ObjectRef":
        if not isinstance(value, Mapping):
            raise CloudContractError("object_ref must be an object")
        _reject_unknown(value, {"uri", "sha256", "size_bytes", "content_type"}, "object_ref")
        try:
            return cls(**dict(value))
        except TypeError as exc:
            raise CloudContractError(f"object_ref is incomplete: {exc}") from exc


@dataclass(frozen=True, slots=True)
class AssetPin:
    """Immutable asset version selected for a production render."""

    asset_id: str
    version: str
    object_ref: ObjectRef
    license_id: str
    license_status: str = "APPROVED"

    def __post_init__(self) -> None:
        _required_id(self.asset_id, "asset_id")
        _required_id(self.version, "asset version")
        _required_id(self.license_id, "license_id")
        if self.license_status not in {"APPROVED", "REVIEW_REQUIRED", "REJECTED"}:
            raise CloudContractError("license_status must be APPROVED, REVIEW_REQUIRED or REJECTED")
        if not isinstance(self.object_ref, ObjectRef):
            raise CloudContractError("object_ref must be an ObjectRef")

    def require_approved(self) -> None:
        if self.license_status != "APPROVED":
            raise CloudContractError(f"asset {self.asset_id} is not approved for rendering")

    def to_dict(self) -> dict[str, Any]:
        return {"asset_id": self.asset_id, "version": self.version, "object_ref": self.object_ref.to_dict(),
                "license_id": self.license_id, "license_status": self.license_status}

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "AssetPin":
        if not isinstance(value, Mapping):
            raise CloudContractError("asset pin must be an object")
        _reject_unknown(value, {"asset_id", "version", "object_ref", "license_id", "license_status"}, "asset pin")
        try:
            data = dict(value)
            data["object_ref"] = ObjectRef.from_dict(data["object_ref"])
            return cls(**data)
        except (KeyError, TypeError) as exc:
            raise CloudContractError(f"asset pin is incomplete: {exc}") from exc


@dataclass(frozen=True, slots=True)
class RetryPolicy:
    max_attempts: int = 3
    initial_backoff_seconds: int = 15
    max_backoff_seconds: int = 300

    def __post_init__(self) -> None:
        for name, value in (("max_attempts", self.max_attempts), ("initial_backoff_seconds", self.initial_backoff_seconds), ("max_backoff_seconds", self.max_backoff_seconds)):
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise CloudContractError(f"{name} must be a positive integer")
        if self.max_attempts > 10:
            raise CloudContractError("max_attempts must not exceed 10")
        if self.initial_backoff_seconds > self.max_backoff_seconds or self.max_backoff_seconds > 3600:
            raise CloudContractError("retry backoff must be ordered and max at most 3600 seconds")

    def to_dict(self) -> dict[str, int]:
        return {"max_attempts": self.max_attempts, "initial_backoff_seconds": self.initial_backoff_seconds,
                "max_backoff_seconds": self.max_backoff_seconds}

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "RetryPolicy":
        if not isinstance(value, Mapping):
            raise CloudContractError("retry_policy must be an object")
        _reject_unknown(value, {"max_attempts", "initial_backoff_seconds", "max_backoff_seconds"}, "retry_policy")
        try:
            return cls(**dict(value))
        except TypeError as exc:
            raise CloudContractError(f"retry_policy is incomplete: {exc}") from exc


@dataclass(frozen=True, slots=True)
class JobEnvelope:
    """Immutable, portable input envelope for one approved render job."""

    job_id: str
    idempotency_key: str
    project_id: str
    owner_id: str
    created_at: str
    production_json: ObjectRef
    render_plan_sha256: str
    worker_profile: WorkerProfile = WorkerProfile.CPU_STANDARD
    assets: tuple[AssetPin, ...] = field(default_factory=tuple)
    retry_policy: RetryPolicy = field(default_factory=RetryPolicy)
    contract_version: str = CONTRACT_VERSION
    correlation_id: str | None = None

    def __post_init__(self) -> None:
        try:
            parsed_uuid = uuid.UUID(self.job_id)
        except (ValueError, TypeError, AttributeError) as exc:
            raise CloudContractError("job_id must be a canonical UUID") from exc
        if str(parsed_uuid) != self.job_id:
            raise CloudContractError("job_id must use canonical UUID formatting")
        if not isinstance(self.idempotency_key, str) or not _IDEMPOTENCY_RE.fullmatch(self.idempotency_key):
            raise CloudContractError("idempotency_key must contain 16-128 safe characters")
        _required_id(self.project_id, "project_id")
        _required_id(self.owner_id, "owner_id")
        _aware_datetime(self.created_at, "created_at")
        if self.contract_version != CONTRACT_VERSION:
            raise CloudContractError(f"unsupported contract_version: {self.contract_version}")
        _sha256(self.render_plan_sha256, "render_plan_sha256")
        if not isinstance(self.production_json, ObjectRef):
            raise CloudContractError("production_json must be an ObjectRef")
        if not isinstance(self.worker_profile, WorkerProfile):
            raise CloudContractError("worker_profile must be a supported WorkerProfile")
        if not isinstance(self.retry_policy, RetryPolicy):
            raise CloudContractError("retry_policy must be a RetryPolicy")
        if not isinstance(self.assets, tuple) or any(not isinstance(item, AssetPin) for item in self.assets):
            raise CloudContractError("assets must be a tuple of AssetPin values")
        asset_ids = [item.asset_id for item in self.assets]
        if len(asset_ids) != len(set(asset_ids)):
            raise CloudContractError("asset pins must not contain duplicate asset_id values")
        if self.correlation_id is not None:
            _required_id(self.correlation_id, "correlation_id")

    def validate_for_dispatch(self) -> None:
        """Fail closed unless every pinned asset is approved for this render."""
        for asset in self.assets:
            asset.require_approved()

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_version": self.contract_version,
            "job_id": self.job_id,
            "idempotency_key": self.idempotency_key,
            "project_id": self.project_id,
            "owner_id": self.owner_id,
            "created_at": self.created_at,
            "production_json": self.production_json.to_dict(),
            "render_plan_sha256": self.render_plan_sha256,
            "worker_profile": self.worker_profile.value,
            "assets": [asset.to_dict() for asset in self.assets],
            "retry_policy": self.retry_policy.to_dict(),
            "correlation_id": self.correlation_id,
        }

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> "JobEnvelope":
        if not isinstance(value, Mapping):
            raise CloudContractError("job envelope must be an object")
        allowed = {"contract_version", "job_id", "idempotency_key", "project_id", "owner_id", "created_at",
                   "production_json", "render_plan_sha256", "worker_profile", "assets", "retry_policy", "correlation_id"}
        _reject_unknown(value, allowed, "job envelope")
        try:
            data = dict(value)
            data["production_json"] = ObjectRef.from_dict(data["production_json"])
            data["worker_profile"] = WorkerProfile(data.get("worker_profile", WorkerProfile.CPU_STANDARD.value))
            data["assets"] = tuple(AssetPin.from_dict(item) for item in data.get("assets", []))
            data["retry_policy"] = RetryPolicy.from_dict(data.get("retry_policy", {}))
            return cls(**data)
        except (KeyError, TypeError, ValueError) as exc:
            if isinstance(exc, CloudContractError):
                raise
            raise CloudContractError(f"job envelope is invalid or incomplete: {exc}") from exc


@dataclass(frozen=True, slots=True)
class WorkerCapabilities:
    worker_id: str
    profiles: tuple[WorkerProfile, ...]
    blender_version: str
    ffmpeg_version: str
    python_version: str
    max_concurrency: int = 1
    headless: bool = True
    accelerator: str | None = None

    def __post_init__(self) -> None:
        _required_id(self.worker_id, "worker_id")
        if not self.profiles or any(not isinstance(item, WorkerProfile) for item in self.profiles):
            raise CloudContractError("worker must advertise at least one supported profile")
        if len(set(self.profiles)) != len(self.profiles):
            raise CloudContractError("worker profiles must be unique")
        for name in ("blender_version", "ffmpeg_version", "python_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip() or len(value) > 64:
                raise CloudContractError(f"{name} must be a non-empty version label")
        if isinstance(self.max_concurrency, bool) or not isinstance(self.max_concurrency, int) or not 1 <= self.max_concurrency <= 64:
            raise CloudContractError("max_concurrency must be between 1 and 64")
        if self.headless is not True:
            raise CloudContractError("cloud render workers must run headlessly")
        if WorkerProfile.GPU in self.profiles and (not isinstance(self.accelerator, str) or not self.accelerator.strip()):
            raise CloudContractError("GPU profile requires an explicit accelerator capability label")
        if self.accelerator is not None and (not isinstance(self.accelerator, str) or len(self.accelerator) > 128):
            raise CloudContractError("accelerator must be a bounded non-empty capability label")

    def supports(self, profile: WorkerProfile) -> bool:
        return profile in self.profiles


class JobLease(Protocol):
    """Lease data returned by a durable queue. Token is secret and never logged."""

    job: JobEnvelope
    worker_id: str
    attempt: int
    lease_token: str
    expires_at: datetime


@runtime_checkable
class ObjectStorage(Protocol):
    """Object storage port. Implementations must verify hashes on both directions."""

    def put_file(self, source: Path, *, object_key: str, content_type: str) -> ObjectRef: ...
    def download_file(self, reference: ObjectRef, destination: Path) -> None: ...
    def head(self, reference: ObjectRef) -> ObjectRef: ...
    def delete(self, reference: ObjectRef) -> None: ...


@runtime_checkable
class DurableJobQueue(Protocol):
    """Durable queue port. Claim/heartbeat/finish operations must be lease-fenced."""

    def submit(self, envelope: JobEnvelope) -> str: ...
    def claim(self, *, worker_id: str, profiles: Sequence[WorkerProfile], lease_seconds: int) -> JobLease | None: ...
    def heartbeat(self, lease: JobLease, *, lease_seconds: int) -> JobLease: ...
    def request_cancel(self, job_id: str, *, requester_id: str) -> JobState: ...
    def finish(self, lease: JobLease, *, state: JobState, error_code: str | None = None) -> None: ...


def assert_job_transition(current: JobState | str, target: JobState | str) -> None:
    """Validate a state transition; terminal states cannot be reopened."""
    try:
        source_state = JobState(current)
        target_state = JobState(target)
    except ValueError as exc:
        raise CloudContractError(f"unknown job state: {exc}") from exc
    if source_state in _TERMINAL_STATES or target_state not in _ALLOWED_TRANSITIONS[source_state]:
        raise CloudContractError(f"invalid job state transition: {source_state.value} -> {target_state.value}")
