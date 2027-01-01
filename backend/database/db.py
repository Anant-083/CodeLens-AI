import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path(__file__).resolve().parents[2] / "data" / "codelens.db"


class AnalysisDatabase:
    """SQLite storage for repository analysis history."""

    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(DB_PATH)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self):
        with self.connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS analyses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    repository_url TEXT NOT NULL,
                    analyzed_at TEXT NOT NULL,
                    overall_score REAL NOT NULL,
                    quality_score REAL NOT NULL,
                    security_score REAL NOT NULL,
                    grade TEXT NOT NULL,
                    total_issues INTEGER NOT NULL,
                    report_json TEXT NOT NULL
                )
            """)

    def save_analysis(self, repository_url: str, report: dict) -> int:
        scores = report["scores"]
        summary = report["summary"]

        with self.connect() as conn:
            cursor = conn.execute("""
                INSERT INTO analyses (
                    repository_url,
                    analyzed_at,
                    overall_score,
                    quality_score,
                    security_score,
                    grade,
                    total_issues,
                    report_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                repository_url,
                datetime.now(timezone.utc).isoformat(),
                scores["overall_score"],
                scores["quality_score"],
                scores["security_score"],
                scores["grade"],
                summary["total_issues"],
                json.dumps(report),
            ))

            return cursor.lastrowid

    def get_history(self, repository_url: str = None):
        with self.connect() as conn:
            if repository_url:
                rows = conn.execute("""
                    SELECT id, repository_url, analyzed_at,
                           overall_score, quality_score,
                           security_score, grade, total_issues
                    FROM analyses
                    WHERE repository_url = ?
                    ORDER BY id DESC
                    LIMIT 50
                """, (repository_url,)).fetchall()
            else:
                rows = conn.execute("""
                    SELECT id, repository_url, analyzed_at,
                           overall_score, quality_score,
                           security_score, grade, total_issues
                    FROM analyses
                    ORDER BY id DESC
                    LIMIT 50
                """).fetchall()

        return [dict(row) for row in rows]

    def get_analysis(self, analysis_id: int):
        with self.connect() as conn:
            row = conn.execute("""
                SELECT *
                FROM analyses
                WHERE id = ?
            """, (analysis_id,)).fetchone()

        if row is None:
            return None

        result = dict(row)
        result["report"] = json.loads(result.pop("report_json"))
        return result

    def compare_analyses(self, first_id: int, second_id: int):
        first = self.get_analysis(first_id)
        second = self.get_analysis(second_id)

        if first is None or second is None:
            raise ValueError("One or both analyses were not found.")

        if first["repository_url"] != second["repository_url"]:
            raise ValueError(
                "Only analyses of the same repository can be compared."
            )

        return {
            "repository_url": first["repository_url"],
            "first_analysis_id": first_id,
            "second_analysis_id": second_id,
            "score_change": round(
                second["overall_score"] - first["overall_score"], 2
            ),
            "quality_change": round(
                second["quality_score"] - first["quality_score"], 2
            ),
            "security_change": round(
                second["security_score"] - first["security_score"], 2
            ),
            "issue_count_change": (
                second["total_issues"] - first["total_issues"]
            ),
        }