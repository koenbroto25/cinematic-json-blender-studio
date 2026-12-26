"""Typed, fail-closed ToolGateway for scoped read, patch and test actions.

Patch application and rollback require a one-use approval grant verified by the
desktop host. No shell, eval, arbitrary process, or model-controlled command
construction is exposed by this gateway.
"""
from __future__ import annotations

import base64
import hashlib
from contextlib import contextmanager
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Callable

from cinematic_studio.ai.agent_contracts import AgentContractValidator
from cinematic_studio.ai.run_state import WorkspaceFileLockManager, WorkspaceLockConflict
from cinematic_studio.core.process import run_bounded
from cinematic_studio.core.sandbox import SandboxUnavailable, build_sandbox_command


class ToolGatewayError(RuntimeError):
    pass


class ToolGateway:
    TEST_PROFILES = {
        "contracts": ["tests/test_agent_contracts.py", "tests/test_agent_runtime_safety.py"],
        "ai": ["tests/test_nemotron_provider.py", "tests/test_mission_orchestrator.py"],
        "assets": ["tests/test_asset_catalog.py", "tests/test_asset_scene_composer.py"],
        "qa": ["tests/test_render_quality.py", "tests/test_product_acceptance.py"],
        "control_center": ["tests/test_control_center.py"],
        "blender": ["tests/test_blender_adapter.py", "tests/test_blender_worker.py",
                    "tests/test_asset_scene_composer.py"],
        "full": ["tests/test_contract.py", "tests/test_ai_workforce.py",
                 "tests/test_agent_contracts.py", "tests/test_agent_runtime_safety.py",
                 "tests/test_nemotron_provider.py", "tests/test_mission_orchestrator.py",
                 "tests/test_tool_gateway.py", "tests/test_asset_catalog.py",
                 "tests/test_asset_scene_composer.py",
                 "tests/test_render_quality.py", "tests/test_control_center.py",
                 "tests/test_product_acceptance.py"],
    }
    SECRET_PATTERNS = (
        re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"]{8,}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    )

    def __init__(self, workspace_root: Path, *, contracts: AgentContractValidator | None = None,
                 timeout_seconds: int = 300, output_limit: int = 200_000,
                 approval_verifier: Callable[[dict[str, Any]], bool] | None = None):
        self.root = Path(workspace_root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.contracts = contracts or AgentContractValidator()
        self.timeout_seconds = max(1, min(int(timeout_seconds), 600))
        self.output_limit = max(4096, min(int(output_limit), 1_000_000))
        self.approval_verifier = approval_verifier
        self.locks = WorkspaceFileLockManager(self.root)
        self.directory = self.root / ".agent-toolgateway"
        self.patch_dir = self.directory / "patch-proposals"
        for directory in (self.directory, self.patch_dir):
            if directory.is_symlink():
                raise ToolGatewayError("ToolGateway storage directories cannot be symlinks")
            directory.mkdir(parents=True, exist_ok=True)
            try:
                directory.resolve().relative_to(self.root)
            except ValueError as exc:
                raise ToolGatewayError("ToolGateway storage must remain inside the project root") from exc
        self.directory = self.directory.resolve()
        self.patch_dir = self.patch_dir.resolve()

    def _resolve(self, relative: str) -> Path:
        if not isinstance(relative, str) or not relative or "\\" in relative or ":" in relative:
            raise ToolGatewayError("Unsafe workspace path")
        path = PurePosixPath(relative)
        if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
            raise ToolGatewayError("Unsafe workspace path")
        target = (self.root / Path(*path.parts)).resolve(strict=False)
        try:
            target.relative_to(self.root)
        except ValueError as exc:
            raise ToolGatewayError("Workspace path escapes the project root") from exc
        return target

    def _authorized(self, relative: str, authorized: list[str]) -> Path:
        target = self._resolve(relative)
        roots = [self._resolve(item) for item in authorized]
        if not any(target == root or root in target.parents for root in roots):
            raise ToolGatewayError("Path is outside the task-authorized scope")
        return target


    def _atomic_write(self, path: Path, content: bytes) -> None:
        if path.is_symlink():
            raise ToolGatewayError("Refusing to replace a symlink")
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            path.parent.resolve().relative_to(self.root)
        except ValueError as exc:
            raise ToolGatewayError("Atomic write target is outside the project root") from exc
        fd, temporary = tempfile.mkstemp(prefix=".gateway-", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(content)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    @staticmethod
    def _apply_unified_diff(original: str, patch_text: str, target_path: str) -> str:
        lines = patch_text.splitlines(keepends=True)
        if len(lines) < 3 or lines[0].rstrip("\r\n") != f"--- a/{target_path}" or lines[1].rstrip("\r\n") != f"+++ b/{target_path}":
            raise ToolGatewayError("Patch must target exactly one authorized file")
        original_lines = original.splitlines(keepends=True)
        output: list[str] = []
        old_cursor = 0
        index = 2
        hunk_count = 0
        header = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:.*)?$")
        while index < len(lines):
            match = header.match(lines[index].rstrip("\r\n"))
            if not match:
                raise ToolGatewayError("Patch contains an unsupported or malformed hunk")
            old_start = int(match.group(1))
            old_count = int(match.group(2) or "1")
            new_count = int(match.group(4) or "1")
            target_index = max(0, old_start - 1)
            if target_index < old_cursor or target_index > len(original_lines):
                raise ToolGatewayError("Patch hunks overlap or target an invalid line")
            output.extend(original_lines[old_cursor:target_index])
            old_cursor = target_index
            consumed = added = 0
            index += 1
            while index < len(lines) and not lines[index].startswith("@@ "):
                line = lines[index]
                if line.startswith("\\ No newline"):
                    raise ToolGatewayError("No-newline patch markers are not supported")
                if not line:
                    raise ToolGatewayError("Patch contains an empty malformed line")
                marker, body = line[0], line[1:]
                if marker == " ":
                    if old_cursor >= len(original_lines) or original_lines[old_cursor] != body:
                        raise ToolGatewayError("Patch context does not match the current file")
                    output.append(body)
                    old_cursor += 1
                    consumed += 1
                    added += 1
                elif marker == "-":
                    if old_cursor >= len(original_lines) or original_lines[old_cursor] != body:
                        raise ToolGatewayError("Patch removal does not match the current file")
                    old_cursor += 1
                    consumed += 1
                elif marker == "+":
                    output.append(body)
                    added += 1
                else:
                    raise ToolGatewayError("Patch contains an unsupported line marker")
                index += 1
            if consumed != old_count or added != new_count:
                raise ToolGatewayError("Patch hunk line counts do not match its header")
            hunk_count += 1
        if hunk_count == 0:
            raise ToolGatewayError("Patch contains no hunks")
        output.extend(original_lines[old_cursor:])
        return "".join(output)

    def _patch_path(self, patch_id: str) -> Path:
        if not isinstance(patch_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", patch_id):
            raise ToolGatewayError("Invalid patch ID")
        return self.patch_dir / f"{patch_id}.json"

    def _load_patch(self, patch_id: str) -> tuple[Path, dict[str, Any]]:
        path = self._patch_path(patch_id)
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 150_000:
            raise ToolGatewayError("Patch proposal is missing, unsafe, or exceeds the review limit")
        try:
            wrapper = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ToolGatewayError("Patch proposal record is invalid") from exc
        if not isinstance(wrapper, dict) or not isinstance(wrapper.get("artifact"), dict):
            raise ToolGatewayError("Patch proposal structure is invalid")
        return path, wrapper

    def _save_patch(self, path: Path, wrapper: dict[str, Any]) -> None:
        self._atomic_write(path, json.dumps(wrapper, ensure_ascii=False, indent=2).encode("utf-8"))

    def _require_owner_grant(self, request: dict[str, Any]) -> dict[str, Any]:
        grant = request["authorization"]
        if (not grant.get("owner_approved") or not grant.get("grant_id")
                or not grant.get("approved_by") or not grant.get("approved_at")):
            raise ToolGatewayError("A recorded owner approval grant is required")
        scoped_grant = {key: value for key, value in grant.items() if key != "principal_type"}
        scoped_grant.update({"action": request["operation"],
                             "resource": request.get("arguments", {}).get("patch_id")})
        if self.approval_verifier is None or not self.approval_verifier(scoped_grant):
            raise ToolGatewayError("Owner approval grant could not be verified by the host")
        return grant

    @contextmanager
    def _target_lock(self, relative_path: str, *, owner_id: str):
        try:
            with self.locks.hold(relative_path, owner_id=owner_id):
                yield
        except WorkspaceLockConflict as exc:
            raise ToolGatewayError(f"Patch target is locked by another task: {relative_path}") from exc

    def _run_tests(self, profile: str) -> dict[str, Any]:
        paths = self.TEST_PROFILES.get(profile)
        if not paths:
            raise ToolGatewayError("Unknown registered test profile")
        command = [sys.executable, "-m", "unittest", *paths, "-v"]
        # Pass only runtime essentials. In particular, never inherit API keys,
        # cloud credentials, proxy credentials, or arbitrary PYTHON* settings.
        env = {
            key: os.environ[key]
            for key in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "TMPDIR", "LANG", "LC_ALL")
            if key in os.environ
        }
        env.update({
            "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUTF8": "1",
            "PYTHONSAFEPATH": "1",
        })
        try:
            # Agent-controlled test execution is always sandbox-required. A
            # missing OS backend blocks the task before any child is created.
            command = build_sandbox_command(command, self.root)
        except SandboxUnavailable as exc:
            return {"status": "blocked", "returncode": None, "stdout": "",
                    "stderr": str(exc), "command_profile": profile,
                    "sandbox": "required-unavailable"}
        try:
            result = run_bounded(
                command, cwd=self.root, env=env, capture_output=True,
                text=True, timeout=self.timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            stdout = (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            return {"status": "timeout", "returncode": None,
                    "stdout": stdout[-self.output_limit:], "stderr": "Registered test profile timed out"}
        return {"status": "passed" if result.returncode == 0 else "failed",
                "returncode": result.returncode,
                "stdout": result.stdout[-self.output_limit:],
                "stderr": result.stderr[-self.output_limit:],
                "command_profile": profile}

    def execute(self, request: dict[str, Any]) -> dict[str, Any]:
        checked = self.contracts.validate_tool_request(request)
        if not checked.get("valid"):
            raise ToolGatewayError("Tool request denied: " + "; ".join(checked.get("errors", [])))
        operation = request["operation"]
        args = request["arguments"]
        authorized = request["workspace_scope"]["authorized_paths"]
        base = {"request_id": request["request_id"], "operation": operation, "completed_at": datetime.now(timezone.utc).isoformat()}

        if operation == "repository.read":
            relative = args.get("path")
            if not isinstance(relative, str):
                raise ToolGatewayError("repository.read requires a relative path")
            path = self._authorized(relative, authorized)
            if not path.is_file() or path.stat().st_size > self.output_limit:
                raise ToolGatewayError("File is missing, not regular, or exceeds the read limit")
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                raise ToolGatewayError("File is not readable UTF-8 text") from exc
            return {**base, "status": "success", "data": {"path": relative, "content": content}}

        if operation == "patch.propose":
            relative = args.get("path")
            patch_text = args.get("patch_text")
            if not isinstance(relative, str) or not isinstance(patch_text, str) or not patch_text.strip():
                raise ToolGatewayError("patch.propose requires path and non-empty patch_text")
            target = self._authorized(relative, authorized)
            if target.is_symlink() or not target.is_file() or target.stat().st_size > 1_000_000:
                raise ToolGatewayError("Patch target must be a regular UTF-8 file no larger than 1 MB")
            if len(patch_text.encode("utf-8")) > 100_000:
                raise ToolGatewayError("Patch proposal exceeds 100 KB")
            try:
                original = target.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                raise ToolGatewayError("Patch target is not readable UTF-8 text") from exc
            updated = self._apply_unified_diff(original, patch_text, relative)
            before_sha = hashlib.sha256(original.encode("utf-8")).hexdigest()
            after_sha = hashlib.sha256(updated.encode("utf-8")).hexdigest()
            digest = hashlib.sha256(patch_text.encode("utf-8")).hexdigest()
            artifact = {"patch_id": request["request_id"], "mission_id": request["correlation_id"],
                        "task_id": args.get("task_id", request["correlation_id"]), "status": "proposed",
                        "files": [{"path": relative, "before_sha256": before_sha, "after_sha256": after_sha}],
                        "diff_sha256": digest, "risk_level": "low" if relative.startswith("tests/") else "medium",
                        "review_status": "pending", "reviewed_by": None, "reviewed_at": None}
            validation = self.contracts.validate("patch_artifact", artifact)
            if not validation["valid"]:
                raise ToolGatewayError("Patch artifact contract invalid: " + "; ".join(validation["errors"]))
            destination = self._patch_path(request["request_id"])
            if destination.exists():
                raise ToolGatewayError("Patch proposal request_id already exists")
            self._save_patch(destination, {
                "artifact": artifact, "patch_text": patch_text,
                "workspace_scope": request["workspace_scope"], "agent_id": request["agent_id"],
            })
            return {**base, "status": "proposed", "data": {"artifact": destination.relative_to(self.root).as_posix(),
                    "patch_sha256": digest, "applied": False, "base_sha256": before_sha, "after_sha256": after_sha}}

        if operation == "patch.apply":
            grant = self._require_owner_grant(request)
            patch_id = args.get("patch_id")
            patch_path, wrapper = self._load_patch(patch_id)
            artifact = wrapper["artifact"]
            if wrapper.get("workspace_scope") != request["workspace_scope"] or wrapper.get("agent_id") != request["agent_id"]:
                raise ToolGatewayError("Patch apply scope or agent identity differs from the original proposal")
            if artifact.get("status") != "proposed" or artifact.get("review_status") != "pending":
                raise ToolGatewayError("Only a pending patch proposal can be applied")
            file_record = artifact["files"][0]
            target = self._authorized(file_record["path"], authorized)
            with self._target_lock(file_record["path"], owner_id=patch_id):
                if target.is_symlink() or not target.is_file() or target.stat().st_size > 1_000_000:
                    raise ToolGatewayError("Patch target is missing, unsafe, or exceeds the apply limit")
                original = target.read_text(encoding="utf-8")
                before_sha = hashlib.sha256(original.encode("utf-8")).hexdigest()
                if before_sha != file_record["before_sha256"]:
                    raise ToolGatewayError("Patch target changed after proposal; create a fresh patch")
                updated = self._apply_unified_diff(original, wrapper["patch_text"], file_record["path"])
                after_sha = hashlib.sha256(updated.encode("utf-8")).hexdigest()
                if after_sha != file_record["after_sha256"]:
                    raise ToolGatewayError("Patch result hash differs from the reviewed proposal")
                backup_dir = self.directory / "patch-backups"
                backup = backup_dir / f"{patch_id}.json"
                if backup.exists():
                    raise ToolGatewayError("Patch backup already exists; refusing a second apply")
                self._atomic_write(backup, json.dumps({
                    "patch_id": patch_id, "target_path": file_record["path"],
                    "before_sha256": before_sha, "after_sha256": after_sha,
                    "original_b64": base64.b64encode(original.encode("utf-8")).decode("ascii"),
                    "approval_grant_id": grant["grant_id"], "created_at": base["completed_at"],
                }, ensure_ascii=False, indent=2).encode("utf-8"))
                self._atomic_write(target, updated.encode("utf-8"))
                artifact["status"] = "applied"
                artifact["review_status"] = "approved"
                artifact["reviewed_by"] = grant["approved_by"]
                artifact["reviewed_at"] = grant["approved_at"]
                self._save_patch(patch_path, wrapper)
                return {**base, "status": "applied", "data": {"patch_id": patch_id,
                        "path": file_record["path"], "after_sha256": after_sha, "rollback_available": True}}

        if operation == "patch.rollback":
            grant = self._require_owner_grant(request)
            patch_id = args.get("patch_id")
            patch_path, wrapper = self._load_patch(patch_id)
            artifact = wrapper["artifact"]
            if wrapper.get("workspace_scope") != request["workspace_scope"] or wrapper.get("agent_id") != request["agent_id"]:
                raise ToolGatewayError("Patch rollback scope or agent identity differs from the original proposal")
            if artifact.get("status") != "applied":
                raise ToolGatewayError("Only an applied patch can be rolled back")
            backup_path = self.directory / "patch-backups" / f"{patch_id}.json"
            if backup_path.is_symlink() or not backup_path.is_file() or backup_path.stat().st_size > 2_000_000:
                raise ToolGatewayError("Verified patch backup is missing")
            backup = json.loads(backup_path.read_text(encoding="utf-8"))
            target = self._authorized(backup["target_path"], authorized)
            with self._target_lock(backup["target_path"], owner_id=patch_id):
                if target.is_symlink() or not target.is_file():
                    raise ToolGatewayError("Rollback target is missing or unsafe")
                current_sha = hashlib.sha256(target.read_bytes()).hexdigest()
                if current_sha != backup["after_sha256"]:
                    raise ToolGatewayError("Target changed after patch application; refusing unsafe rollback")
                original_bytes = base64.b64decode(backup["original_b64"], validate=True)
                if hashlib.sha256(original_bytes).hexdigest() != backup["before_sha256"]:
                    raise ToolGatewayError("Patch backup integrity check failed")
                self._atomic_write(target, original_bytes)
                artifact["status"] = "reverted"
                artifact["review_status"] = "approved"
                artifact["reviewed_by"] = grant["approved_by"]
                artifact["reviewed_at"] = grant["approved_at"]
                self._save_patch(patch_path, wrapper)
                return {**base, "status": "reverted", "data": {"patch_id": patch_id,
                        "path": backup["target_path"], "restored_sha256": backup["before_sha256"]}}

        if operation == "tests.run":
            profile = args.get("profile")
            result = self._run_tests(profile)
            return {**base, "status": result["status"], "data": result}

        if operation == "blender.scene.validate":
            scene = args.get("scene")
            result = self.contracts.validate("blender_scene", scene)
            if result["valid"]:
                result = self.contracts.validate_scene(scene)
            return {**base, "status": "success" if result["valid"] else "invalid", "data": result}

        raise ToolGatewayError(f"Operation is not yet implemented by this gateway: {operation}")
