from collections import Counter
from pathlib import Path
from typing import Any


class CodeLensDelta:
    """Compare findings between two repository analyses."""

    @staticmethod
    def normalize_file_path(file_path: str) -> str:
        """Normalize paths for consistent comparison."""
        return Path(file_path).as_posix().lower()

    @classmethod
    def finding_key(cls, finding: dict[str, Any]) -> tuple:
        """
        Create a stable identifier for a finding.

        Line numbers are intentionally excluded because
        adding lines can shift existing issues.
        """

        return (
            finding.get("tool", ""),
            cls.normalize_file_path(finding.get("file", "")),
            finding.get("code", ""),
            finding.get("message", "").strip().lower(),
        )

    def compare(
        self,
        old_report: dict[str, Any],
        new_report: dict[str, Any],
    ) -> dict[str, Any]:
        """Compare two reports and classify findings."""

        old_findings = old_report.get("findings", [])
        new_findings = new_report.get("findings", [])

        old_counts = Counter(
            self.finding_key(finding)
            for finding in old_findings
        )

        new_counts = Counter(
            self.finding_key(finding)
            for finding in new_findings
        )

        resolved_keys = old_counts - new_counts
        introduced_keys = new_counts - old_counts
        unchanged_keys = old_counts & new_counts

        def extract_findings(
            findings: list[dict[str, Any]],
            remaining: Counter,
        ) -> list[dict[str, Any]]:
            result = []

            for finding in findings:
                key = self.finding_key(finding)

                if remaining[key] > 0:
                    result.append(finding)
                    remaining[key] -= 1

            return result

        resolved = extract_findings(
            old_findings,
            resolved_keys.copy(),
        )

        introduced = extract_findings(
            new_findings,
            introduced_keys.copy(),
        )

        unchanged = extract_findings(
            new_findings,
            unchanged_keys.copy(),
        )

        old_score = old_report.get(
            "scores", {}
        ).get("overall_score", 0)

        new_score = new_report.get(
            "scores", {}
        ).get("overall_score", 0)

        return {
            "summary": {
                "resolved": len(resolved),
                "introduced": len(introduced),
                "unchanged": len(unchanged),
                "old_total": len(old_findings),
                "new_total": len(new_findings),
                "score_change": round(
                    new_score - old_score, 2
                ),
            },
            "resolved_issues": resolved,
            "introduced_issues": introduced,
            "unchanged_issues": unchanged,
        }