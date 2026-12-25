"""Prompt composer — W2.

Builds provider-neutral prompt packets from task instructions, approved context,
exact source strings/fact IDs, reference IDs, and JSON Schema/version.
User copies the prompt to an external LLM interface manually.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class PromptComposer:
    """Composes manual LLM prompt packets."""

    TASKS = {
        "A": "creative_brief",
        "B": "visual_reference_analysis",
        "C": "storyboard_shot_plan",
        "D": "declarative_scene_specification",
        "E": "visual_qa",
    }

    def __init__(self, schema_path: Path):
        self.schema_path = schema_path
        self.schema = json.loads(schema_path.read_text(encoding="utf-8"))

    def compose_packet(
        self,
        task_id: str,
        project_constraints: dict[str, Any],
        approved_context: dict[str, Any],
        source_facts: list[dict[str, Any]],
        reference_ids: list[str],
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        """Build a prompt packet for manual LLM interaction."""
        packet = {
            "task_id": task_id,
            "task_name": self.TASKS.get(task_id, "unknown"),
            "prompt_template_id": task_id,
            "prompt_template_version": "1.0.0",
            "prompt_template_hash": self._hash_schema(),
            "project_constraints": project_constraints,
            "approved_context": approved_context,
            "source_facts": source_facts,
            "reference_ids": reference_ids,
            "json_schema": self.schema,
            "schema_version": "1.0.0",
            "output_instructions": {
                "format": "JSON only",
                "no_explanatory_text": True,
                "no_executable_code": True,
                "exact_display_strings": True,
            },
            "correlation_id": correlation_id or f"llm-{task_id}-{datetime.now(timezone.utc).isoformat()}",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        return packet

    def to_text(self, packet: dict[str, Any]) -> str:
        """Serialize packet as plain text for copying to LLM interface."""
        lines = [
            f"Task: {packet['task_name']} ({packet['task_id']})",
            f"Template: {packet['prompt_template_id']} v{packet['prompt_template_version']}",
            f"Correlation ID: {packet['correlation_id']}",
            "",
            "=== PROJECT CONSTRAINTS ===",
            json.dumps(packet["project_constraints"], indent=2),
            "",
            "=== APPROVED CONTEXT ===",
            json.dumps(packet["approved_context"], indent=2),
            "",
            "=== SOURCE FACTS (PRESERVE EXACTLY) ===",
            json.dumps(packet["source_facts"], indent=2),
            "",
            "=== REFERENCE IDs ===",
            json.dumps(packet["reference_ids"], indent=2),
            "",
            "=== JSON SCHEMA (Draft 2020-12) ===",
            json.dumps(packet["json_schema"], indent=2),
            "",
            "=== OUTPUT INSTRUCTIONS ===",
            "Return ONLY valid JSON conforming to the schema above.",
            "No explanatory text before or after the JSON.",
            "No executable code (no Python, JavaScript, shell commands).",
            "Preserve exact display strings byte-for-byte.",
            "Every fact must reference a valid source_id.",
        ]
        return "\n".join(lines)

    def save_packet(self, packet: dict[str, Any], path: Path) -> None:
        path.write_text(json.dumps(packet, indent=2), encoding="utf-8")

    def save_text(self, packet: dict[str, Any], path: Path) -> None:
        path.write_text(self.to_text(packet), encoding="utf-8")

    def _hash_schema(self) -> str:
        import hashlib
        return hashlib.sha256(
            json.dumps(self.schema, sort_keys=True).encode("utf-8")
        ).hexdigest()


class RepairPrompt:
    """Bounded repair prompt for invalid LLM responses.

    Prepares a focused correction prompt listing specific validation errors
    without generating any code or making automatic API calls.
    """

    def __init__(self, schema_path: Path):
        self.schema_path = schema_path
        self.schema = json.loads(schema_path.read_text(encoding="utf-8"))

    def compose(
        self,
        task_id: str,
        validation_errors: list[str],
        raw_response: str | None = None,
        correlation_id: str | None = None,
    ) -> dict[str, Any]:
        """Build a bounded repair prompt from validation errors."""
        packet = {
            "task_id": task_id,
            "task_name": "bounded_repair",
            "prompt_template_id": "repair",
            "prompt_template_version": "1.0.0",
            "prompt_template_hash": self._hash_schema(),
            "validation_errors": validation_errors,
            "schema_version": "1.0.0",
            "output_instructions": {
                "format": "JSON only",
                "no_explanatory_text": True,
                "no_executable_code": True,
                "fix_only_listed_errors": True,
                "preserve_all_valid_fields": True,
            },
            "correlation_id": correlation_id or f"repair-{task_id}-{datetime.now(timezone.utc).isoformat()}",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        if raw_response is not None:
            packet["raw_response_excerpt"] = raw_response[:500]
        return packet

    def to_text(self, packet: dict[str, Any]) -> str:
        lines = [
            f"Task: {packet['task_name']} ({packet['task_id']})",
            f"Template: {packet['prompt_template_id']} v{packet['prompt_template_version']}",
            f"Correlation ID: {packet['correlation_id']}",
            "",
            "=== VALIDATION ERRORS TO FIX ===",
        ]
        for i, err in enumerate(packet["validation_errors"], 1):
            lines.append(f"{i}. {err}")
        lines.extend(
            [
                "",
                "=== OUTPUT INSTRUCTIONS ===",
                "Return ONLY corrected valid JSON conforming to the schema.",
                "Fix only the listed errors; preserve all valid fields unchanged.",
                "No explanatory text before or after the JSON.",
                "No executable code.",
            ]
        )
        return "\n".join(lines)


class ResponseImporter:
    """Imports and validates LLM responses manually pasted by the user."""

    def __init__(self, contract_validator):
        self.validator = contract_validator

    def import_response(self, raw_text: str) -> dict[str, Any]:
        """Parse raw LLM response text as JSON and validate."""
        result = {"raw": raw_text, "valid": False, "errors": [], "data": None}

        # Try to extract JSON from response (handle markdown code fences)
        json_text = self._extract_json(raw_text)
        if json_text is None:
            result["errors"].append("Response does not contain valid JSON")
            return result

        try:
            data = json.loads(json_text)
        except json.JSONDecodeError as e:
            result["errors"].append(f"JSON parse error: {e!s}")
            return result

        result["data"] = data
        validation = self.validator.validate(data)
        result["errors"] = validation["schema"] + validation["semantic"]
        result["valid"] = len(result["errors"]) == 0
        return result

    def _extract_json(self, text: str) -> str | None:
        """Extract JSON block from text, handling markdown fences."""
        text = text.strip()

        # Try fenced code block
        if "```json" in text:
            start = text.index("```json") + 7
            end = text.index("```", start)
            return text[start:end].strip()
        if "```" in text:
            start = text.index("```") + 3
            end = text.index("```", start)
            candidate = text[start:end].strip()
            if candidate.startswith("{"):
                return candidate

        # Try raw JSON object
        if text.startswith("{"):
            # Find matching closing brace
            depth = 0
            in_string = False
            escape = False
            for i, ch in enumerate(text):
                if escape:
                    escape = False
                    continue
                if ch == "\\":
                    escape = True
                    continue
                if ch == '"' and not escape:
                    in_string = not in_string
                    continue
                if not in_string:
                    if ch == "{":
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            return text[: i + 1]
        return None
