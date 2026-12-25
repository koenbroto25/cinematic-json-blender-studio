"""QA regression tests — W7.

Runs unit, integration, and rendering regression tests.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any


class QASuite:
    """Runs QA test suites."""

    def __init__(self, repo_root: Path):
        self.repo_root = repo_root

    def run_unit_tests(self) -> dict[str, Any]:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
            cwd=str(self.repo_root),
            capture_output=True, text=True,
        )
        return {
            "command": "python -m unittest discover -s tests -p test_*.py",
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "passed": result.returncode == 0,
        }

    def run_semantic_validation(self, fixture: Path) -> dict[str, Any]:
        result = subprocess.run(
            [sys.executable, "tests/semantic_validator.py", str(fixture)],
            cwd=str(self.repo_root),
            capture_output=True, text=True,
        )
        return {
            "command": f"python tests/semantic_validator.py {fixture}",
            "exit_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "passed": result.returncode == 0,
        }

    def run_all(self, fixtures: list[Path]) -> dict[str, Any]:
        results = {
            "unit_tests": self.run_unit_tests(),
            "semantic_validations": [],
        }
        for fx in fixtures:
            results["semantic_validations"].append({
                "fixture": str(fx),
                **self.run_semantic_validation(fx),
            })
        all_passed = results["unit_tests"]["passed"]
        for sv in results["semantic_validations"]:
            all_passed = all_passed and sv["passed"]
        results["all_passed"] = all_passed
        return results
