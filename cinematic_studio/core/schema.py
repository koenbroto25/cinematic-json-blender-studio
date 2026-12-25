"""Schema validation — W1/W2 core.

Validates production JSON against schemas/production.schema.json (Draft 2020-12)
plus semantic constraints via SemanticValidator.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

# Import semantic validator from tests package
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
from semantic_validator import SemanticValidator  # noqa: E402


class SchemaError(Exception):
    pass


class ProductionContract:
    """Validates production JSON against the canonical schema and semantics."""

    def __init__(self, schema_path: Path | None = None):
        if schema_path is None:
            schema_path = (
                Path(__file__).resolve().parents[2]
                / "schemas"
                / "production.schema.json"
            )
        self.schema_path = schema_path
        self.schema = json.loads(schema_path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(self.schema)
        self.validator = Draft202012Validator(self.schema)

    def validate_schema(self, data: dict[str, Any]) -> list[str]:
        """Return list of schema validation error messages."""
        return [e.message for e in self.validator.iter_errors(data)]

    def validate_semantic(self, data: dict[str, Any]) -> list[str]:
        """Return list of semantic validation error messages."""
        sv = SemanticValidator(data)
        return sv.validate()

    def validate(self, data: dict[str, Any]) -> dict[str, list[str]]:
        """Run both schema and semantic validation. Returns dict of errors."""
        return {
            "schema": self.validate_schema(data),
            "semantic": self.validate_semantic(data),
        }

    def is_valid(self, data: dict[str, Any]) -> bool:
        result = self.validate(data)
        return len(result["schema"]) == 0 and len(result["semantic"]) == 0

    def load_and_validate(self, path: Path) -> dict[str, Any]:
        data = json.loads(path.read_text(encoding="utf-8"))
        result = self.validate(data)
        result["data"] = data
        result["valid"] = self.is_valid(data)
        return result
