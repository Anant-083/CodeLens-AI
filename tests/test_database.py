import pytest

from backend.database import db


@pytest.fixture
def database(tmp_path, monkeypatch):
    test_db = tmp_path / "test_codelens.db"

    monkeypatch.setattr(
        db,
        "DB_PATH",
        test_db,
    )

    return db.AnalysisDatabase()


def sample_report(score=85):
    return {
        "summary": {
            "total_issues": 3,
        },
        "scores": {
            "overall_score": score,
            "quality_score": 90,
            "security_score": 80,
            "grade": "B",
        },
        "findings": [],
    }


def test_save_and_retrieve(database):
    analysis_id = database.save_analysis(
        "https://github.com/example/project",
        sample_report(),
    )

    saved = database.get_analysis(analysis_id)

    assert saved is not None
    assert saved["overall_score"] == 85
    assert saved["report"]["summary"]["total_issues"] == 3


def test_history(database):
    database.save_analysis(
        "https://github.com/example/project",
        sample_report(),
    )

    history = database.get_history()

    assert len(history) == 1


def test_comparison(database):
    url = "https://github.com/example/project"

    first_id = database.save_analysis(
        url,
        sample_report(80),
    )

    second_id = database.save_analysis(
        url,
        sample_report(90),
    )

    result = database.compare_analyses(
        first_id,
        second_id,
    )

    assert result["score_change"] == 10


def test_missing_analysis(database):
    assert database.get_analysis(999999) is None