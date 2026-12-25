"""Task-specific JSON Schema and semantic validation for visual-production outputs."""
from __future__ import annotations

from typing import Any

from jsonschema import Draft202012Validator

from cinematic_studio.ai.standards import get_task_contract, load_task_schema, load_standards


class TaskValidationError(ValueError):
    """Raised when a task output cannot be safely validated."""


_FORBIDDEN_KEYS = {
    "code", "script", "python", "javascript", "shell", "command",
    "commands", "tool_call", "tool_calls", "exec", "eval", "expression",
}


def _walk_forbidden(value: Any, path: str = "$") -> list[str]:
    errors: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in _FORBIDDEN_KEYS:
                errors.append(f"{path}.{key}: executable or tool-invocation field is prohibited")
            errors.extend(_walk_forbidden(child, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors.extend(_walk_forbidden(child, f"{path}[{index}]"))
    return errors


class TaskOutputValidator:
    """Validate intermediate task results; never approves or invokes renderers."""

    def validate(self, task_id: str, data: Any, version: str | None = None) -> dict[str, Any]:
        contract = get_task_contract(task_id, version)
        schema = load_task_schema(task_id, version)
        errors = [
            f"{'.'.join(str(part) for part in error.absolute_path) or '$'}: {error.message}"
            for error in Draft202012Validator(schema).iter_errors(data)
        ]
        if not isinstance(data, dict):
            return {"valid": False, "task_id": task_id, "schema_id": schema["$id"], "errors": errors}
        errors.extend(_walk_forbidden(data))

        if task_id == "STORYBOARD_SHOT_PLAN":
            seen: set[str] = set()
            for index, shot in enumerate(data.get("shots", [])):
                shot_id = shot.get("shot_id")
                if shot_id in seen:
                    errors.append(f"shots[{index}].shot_id: duplicate ID {shot_id}")
                seen.add(shot_id)
                if shot.get("start_frame", 0) > shot.get("end_frame", -1):
                    errors.append(f"shots[{index}]: start_frame must not exceed end_frame")

        if task_id == "SCENE_SPECIFICATION":
            object_ids = [item.get("object_id") for item in data.get("objects", [])]
            if len(object_ids) != len(set(object_ids)):
                errors.append("objects: object_id values must be unique")
            operation_ids: set[str] = set()
            for index, operation in enumerate(data.get("operations", [])):
                operation_id = operation.get("operation_id")
                if operation_id in operation_ids:
                    errors.append(f"operations[{index}].operation_id: duplicate ID {operation_id}")
                operation_ids.add(operation_id)
                if operation.get("target_id") not in object_ids:
                    errors.append(f"operations[{index}].target_id: target does not resolve to an object")
                if operation.get("start_frame", 0) > operation.get("end_frame", -1):
                    errors.append(f"operations[{index}]: start_frame must not exceed end_frame")
                if operation.get("end_frame", 0) >= data.get("duration_frames", 0):
                    errors.append(f"operations[{index}]: end_frame must be inside duration_frames")

        if task_id == "VISUAL_PRODUCTION_BRIEF":
            declared = set(data.get("source_references", []))
            for index, point in enumerate(data.get("source_supported_points", [])):
                if not set(point.get("source_reference_ids", [])).issubset(declared):
                    errors.append(f"source_supported_points[{index}]: reference ID missing from source_references")

        if task_id == "STYLE_BIBLE":
            style_ids = {item.get("id") for item in load_standards()["styles"]["profiles"]}
            if data.get("style_id") not in style_ids:
                errors.append("style_id: must identify one of the eight registered core styles")

        if task_id == "STYLE_ADAPTATION":
            style_ids = {item.get("id") for item in load_standards()["styles"]["profiles"]}
            if data.get("source_style_id") not in style_ids:
                errors.append("source_style_id: must identify one of the eight registered core styles")
            if data.get("target_style_id") not in style_ids:
                errors.append("target_style_id: must identify one of the eight registered core styles")

        if task_id == "VISUAL_QA_ADVISORY" and data.get("human_review_required") is not True:
            errors.append("human_review_required: advisory output cannot bypass human review")

        return {
            "valid": not errors,
            "task_id": task_id,
            "task_version": contract["version"],
            "schema_id": schema["$id"],
            "errors": errors,
            "status": "REVIEW_REQUIRED" if not errors else "VALIDATION_FAILED",
            "approval_status": "NOT_APPROVED",
        }
