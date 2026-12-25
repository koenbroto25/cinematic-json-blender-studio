"""Load local .env files without printing, transmitting or committing secrets."""
from __future__ import annotations

import os
from pathlib import Path


class EnvironmentLoadError(RuntimeError):
    pass


def load_local_environment(path: Path | str = ".env", *, override: bool = False) -> dict[str, str]:
    """Load a simple KEY=VALUE .env file into process env.

    This intentionally supports a limited dotenv syntax and never reads env files
    implicitly. Caller must explicitly select a path. Values are never returned.
    """
    source = Path(path).expanduser()
    if not source.exists():
        raise EnvironmentLoadError(f"Environment file not found: {source}")
    if not source.is_file():
        raise EnvironmentLoadError(f"Environment path is not a file: {source}")
    parsed: dict[str, str] = {}
    resolved_source = source.resolve()
    for line_number, raw in enumerate(source.read_text(encoding="utf-8-sig").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            raise EnvironmentLoadError(f"Invalid environment assignment at line {line_number}")
        name, value = line.split("=", 1)
        name = name.strip()
        value = value.strip()
        if not name or not name.replace("_", "").isalnum() or name[0].isdigit():
            raise EnvironmentLoadError(f"Invalid environment variable name at line {line_number}")
        if value.startswith(("'", '"')):
            quote = value[0]
            if len(value) < 2 or value[-1] != quote:
                raise EnvironmentLoadError(f"Unclosed quoted value at line {line_number}")
            value = value[1:-1]
        else:
            value = value.split(" #", 1)[0].strip()
        if name == "GOOGLE_API_KEY_0" or (name.startswith("GOOGLE_API_KEY_") and name[len("GOOGLE_API_KEY_"):].isdigit() and not 1 <= int(name[len("GOOGLE_API_KEY_"):]) <= 152):
            raise EnvironmentLoadError(f"Unsupported Gemini credential slot at line {line_number}")
        parsed[name] = value
    for name, value in parsed.items():
        if override or name not in os.environ:
            os.environ[name] = value
    return {"loaded": str(resolved_source), "variable_count": len(parsed), "secret_values_exposed": False}
