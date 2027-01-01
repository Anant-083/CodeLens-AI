import json

from backend.services.repository import RepositoryProcessor
from backend.services.analysis_engine import AnalysisEngine


GITHUB_URL = "https://github.com/Anant-083/Ingres-App"


def main():
    processor = RepositoryProcessor()

    print("Downloading GitHub repository...")

    project_path, temp_dir = processor.download(GITHUB_URL)

    try:
        print("Repository downloaded successfully!")

        python_files = list(project_path.rglob("*.py"))

        print(f"Python files found: {len(python_files)}")

        print("\nRunning CodeLens-AI analysis...")

        engine = AnalysisEngine()

        report = engine.analyze(str(project_path))

        print("\nAnalysis Results")
        print("=" * 40)

        print(json.dumps(report["summary"], indent=4))
        print(json.dumps(report["scores"], indent=4))

    finally:
        temp_dir.cleanup()


if __name__ == "__main__":
    main()