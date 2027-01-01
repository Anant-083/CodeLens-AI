from typing import Any


class CodeScorer:
    """Custom repository scoring engine for CodeLens-AI."""

    SEVERITY_WEIGHTS = {
        "HIGH": 15,
        "MEDIUM": 7,
        "LOW": 3,
    }

    QUALITY_PENALTY = 2

    QUALITY_WEIGHT = 0.40
    SECURITY_WEIGHT = 0.60

    @staticmethod
    def clamp(value: float) -> float:
        """Keep scores between 0 and 100."""
        return max(0.0, min(100.0, value))

    def calculate_quality_score(
        self,
        ruff_results: dict[str, Any],
    ) -> float:
        """Calculate code quality from Ruff findings."""

        total_issues = len(ruff_results.get("issues", []))

        penalty = total_issues * self.QUALITY_PENALTY

        return self.clamp(100 - penalty)

    def calculate_security_score(
        self,
        bandit_results: dict[str, Any],
    ) -> float:
        """Calculate security score using severity weights."""

        penalty = 0

        for issue in bandit_results.get("issues", []):
            severity = issue.get("severity", "LOW").upper()

            penalty += self.SEVERITY_WEIGHTS.get(
                severity,
                self.SEVERITY_WEIGHTS["LOW"],
            )

        return self.clamp(100 - penalty)

    @staticmethod
    def get_grade(score: float) -> str:
        """Convert a numeric score into a grade."""

        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        return "F"

    def calculate(
        self,
        ruff_results: dict[str, Any],
        bandit_results: dict[str, Any],
    ) -> dict[str, Any]:
        """Generate a combined repository assessment."""

        quality_score = self.calculate_quality_score(
            ruff_results
        )

        security_score = self.calculate_security_score(
            bandit_results
        )

        overall_score = (
            quality_score * self.QUALITY_WEIGHT
            + security_score * self.SECURITY_WEIGHT
        )

        overall_score = round(overall_score, 2)

        return {
            "quality_score": round(quality_score, 2),
            "security_score": round(security_score, 2),
            "overall_score": overall_score,
            "grade": self.get_grade(overall_score),
            "total_quality_issues": len(
                ruff_results.get("issues", [])
            ),
            "total_security_issues": len(
                bandit_results.get("issues", [])
            ),
            "scoring_version": "1.0",
        }