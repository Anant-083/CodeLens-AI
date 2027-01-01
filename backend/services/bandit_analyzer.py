import json
import subprocess
import sys
from pathlib import Path


class BanditAnalyzer:
    """Analyze Python code for potential security vulnerabilities."""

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
            "bandit",
            "-r",
            str(path),
            "-f",
            "json",
            "-q",
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(
                "Bandit analysis timed out."
            ) from exc

        if result.returncode not in (0, 1):
            raise RuntimeError(
                f"Bandit analysis failed: {result.stderr}"
            )

        try:
            report = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                "Bandit returned invalid JSON."
            ) from exc

        issues = []

        for finding in report.get("results", []):
            issues.append(
                {
                    "tool": "bandit",
                    "file": finding["filename"],
                    "line": finding["line_number"],
                    "code": finding["test_id"],
                    "message": finding["issue_text"],
                    "severity": finding["issue_severity"],
                    "confidence": finding["issue_confidence"],
                }
            )

        return {
            "tool": "bandit",
            "project": str(path),
            "total_issues": len(issues),
            "issues": issues,
        }