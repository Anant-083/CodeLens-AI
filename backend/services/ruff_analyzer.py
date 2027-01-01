import json
import subprocess
import sys
from pathlib import Path


class RuffAnalyzer:
    """Analyze Python code using Ruff."""

    def analyze(self, project_path: str) -> dict:
        path = Path(project_path).resolve()

        if not path.exists():
            raise FileNotFoundError(
                f"Project path does not exist: {path}"
            )

        if not path.is_dir():
            raise ValueError("Expected a project directory.")

        command = [
            sys.executable,
            "-m",
            "ruff",
            "check",
            str(path),
            "--output-format",
            "json",
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

        if result.returncode not in (0, 1):
            raise RuntimeError(
                f"Ruff analysis failed: {result.stderr}"
            )

        try:
            findings = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "Ruff returned invalid JSON."
            ) from exc

        issues = []

        for finding in findings:
            issues.append(
                {
                    "tool": "ruff",
                    "file": finding["filename"],
                    "line": finding["location"]["row"],
                    "column": finding["location"]["column"],
                    "code": finding["code"],
                    "message": finding["message"],
                    "fix_available": finding.get("fix") is not None,
                }
            )

        return {
            "tool": "ruff",
            "project": str(path),
            "total_issues": len(issues),
            "issues": issues,
        }