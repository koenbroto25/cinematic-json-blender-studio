"""Backward-compatible test import shim; runtime implementation lives in cinematic_studio.core.semantic."""
from cinematic_studio.core.semantic import SemanticError, SemanticValidator, validate_file

__all__ = ["SemanticError", "SemanticValidator", "validate_file"]
