import json

from backend.services.analysis_engine import AnalysisEngine


def main():
    engine = AnalysisEngine()

    print("Starting CodeLens-AI analysis...\n")

    report = engine.analyze("backend")

    print("Analysis completed!\n")

    print(json.dumps(report, indent=4))


if __name__ == "__main__":
    main()