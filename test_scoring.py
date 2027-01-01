import json

from backend.services.ruff_analyzer import RuffAnalyzer
from backend.services.bandit_analyzer import BanditAnalyzer
from backend.services.scoring import CodeScorer


PROJECT_PATH = "backend"


def main():
    print("Running Ruff analysis...")
    ruff_results = RuffAnalyzer().analyze(PROJECT_PATH)

    print("Running Bandit analysis...")
    bandit_results = BanditAnalyzer().analyze(PROJECT_PATH)

    print("Calculating repository score...")
    score = CodeScorer().calculate(
        ruff_results,
        bandit_results,
    )

    print("\nCodeLens-AI Analysis Report")
    print("=" * 40)

    print(json.dumps(score, indent=4))


if __name__ == "__main__":
    main()