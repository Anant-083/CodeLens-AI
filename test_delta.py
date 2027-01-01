import json

from backend.database.db import AnalysisDatabase
from backend.services.delta import CodeLensDelta


def main():
    database = AnalysisDatabase()

    history = database.get_history()

    if len(history) < 2:
        print("At least two saved analyses are required.")
        return

    first_id = history[1]["id"]
    second_id = history[0]["id"]

    first = database.get_analysis(first_id)
    second = database.get_analysis(second_id)

    if first["repository_url"] != second["repository_url"]:
        print("The two latest scans belong to different repositories.")
        return

    delta = CodeLensDelta()

    comparison = delta.compare(
        first["report"],
        second["report"],
    )

    print("CodeLens Delta Report")
    print("=" * 40)

    print(json.dumps(
        comparison["summary"],
        indent=4,
    ))


if __name__ == "__main__":
    main()