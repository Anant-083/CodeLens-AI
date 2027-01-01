from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.services.ruff_analyzer import RuffAnalyzer
from backend.services.bandit_analyzer import BanditAnalyzer
from backend.services.scoring import CodeScorer


class AnalysisEngine:
    """Unified code analysis pipeline."""

    def __init__(self):
        self.ruff = RuffAnalyzer()
        self.bandit = BanditAnalyzer()
        self.scorer = CodeScorer()

    @staticmethod
    def normalize_findings(
        ruff_results: dict[str, Any],
        bandit_results: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Convert findings into a consistent structure."""

        normalized = []

        for issue in ruff_results.get("issues", []):
            normalized.append(
                {
                    "tool": "ruff",
                    "category": "code_quality",
                    "file": issue["file"],
                    "line": issue["line"],
                    "column": issue.get("column"),
                    "code": issue["code"],
                    "message": issue["message"],
                    "severity": "LOW",
                    "confidence": None,
                    "fix_available": issue.get(
                        "fix_available", False
                    ),
                }
            )

        for issue in bandit_results.get("issues", []):
            normalized.append(
                {
                    "tool": "bandit",
                    "category": "security",
                    "file": issue["file"],
                    "line": issue["line"],
                    "column": None,
                    "code": issue["code"],
                    "message": issue["message"],
                    "severity": issue["severity"],
                    "confidence": issue.get("confidence"),
                    "fix_available": False,
                }
            )

        severity_priority = {
            "HIGH": 0,
            "MEDIUM": 1,
            "LOW": 2,
        }

        normalized.sort(
            key=lambda issue: (
                severity_priority.get(
                    issue["severity"], 3
                ),
                issue["file"],
                issue["line"],
            )
        )

        return normalized

    def analyze(self, project_path: str) -> dict[str, Any]:
        """Run complete static analysis on a local project."""

        path = Path(project_path).resolve()

        if not path.exists():
            raise FileNotFoundError(
                f"Project does not exist: {path}"
            )

        if not path.is_dir():
            raise ValueError(
                "Project path must be a directory."
            )

        ruff_results = self.ruff.analyze(str(path))
        bandit_results = self.bandit.analyze(str(path))

        scores = self.scorer.calculate(
            ruff_results,
            bandit_results,
        )

        findings = self.normalize_findings(
            ruff_results,
            bandit_results,
        )

        return {
            "project": path.name,
            "project_path": str(path),
            "analyzed_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "summary": {
                "total_issues": len(findings),
                "quality_issues": ruff_results[
                    "total_issues"
                ],
                "security_issues": bandit_results[
                    "total_issues"
                ],
            },
            "scores": scores,
            "findings": findings,
        }