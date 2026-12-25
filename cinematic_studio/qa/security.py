"""Security checks — W7.

Path traversal protection, input validation, file safety, resource limits.
"""

from __future__ import annotations

import os
import re
from pathlib import Path


class SecurityError(Exception):
    pass


FORBIDDEN_PATTERNS = [
    r"\.\./",
    r"\.\.\\",
    r"/etc/",
    r"C:\\Windows",
    r"/proc/",
    r"/sys/",
]


def validate_path_safe(project_root: Path, user_path: str | Path) -> Path:
    """Ensure a path does not escape the project root."""
    root = Path(project_root).resolve(strict=True)
    candidate = Path(user_path)
    if candidate.is_absolute():
        raise SecurityError('Absolute paths are not allowed; provide a project-relative path')
    if chr(0) in str(candidate):
        raise SecurityError('NUL bytes are not allowed in paths')
    target = (root / candidate).resolve(strict=False)
    try:
        target.relative_to(root)
    except ValueError:
        raise SecurityError(
            f"Path traversal detected: {user_path} escapes project root"
        )
    return target


def validate_no_executable_code(data: str) -> None:
    """Reject strings containing executable code patterns."""
    patterns = [
        r"import\s+os",
        r"import\s+subprocess",
        r"exec\s*\(",
        r"eval\s*\(",
        r"system\s*\(",
        r"__import__",
        r"<script",
        r"javascript:",
    ]
    for pat in patterns:
        if re.search(pat, data, re.IGNORECASE):
            raise SecurityError(
                f"Forbidden code pattern detected: {pat}"
            )


def check_no_secrets(text: str) -> list[str]:
    """Scan for potential secrets/keys in text."""
    findings: list[str] = []
    patterns = {
        "api_key": r"api[_-]?key\s*[:=]\s*[^\s]+",
        "secret": r"secret\s*[:=]\s*[^\s]+",
        "password": r"password\s*[:=]\s*[^\s]+",
        "token": r"token\s*[:=]\s*[^\s]+",
    }
    for name, pat in patterns.items():
        if re.search(pat, text, re.IGNORECASE):
            findings.append(f"Potential {name} found")
    return findings


def validate_file_size(path: Path, max_mb: int = 1000) -> None:
    """Reject files exceeding size limit."""
    if path.exists() and path.stat().st_size > max_mb * 1024 * 1024:
        raise SecurityError(
            f"File exceeds size limit: {path} ({path.stat().st_size} bytes)"
        )
