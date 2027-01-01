from backend.services.ruff_analyzer import RuffAnalyzer
from backend.services.bandit_analyzer import BanditAnalyzer
from backend.services.scoring import CodeScorer
from backend.services.delta import CodeLensDelta


def test_ruff_detects_unused_import(tmp_path):
    file = tmp_path / "sample.py"

    file.write_text(
        "import os\n\nprint('Hello')\n",
        encoding="utf-8",
    )

    result = RuffAnalyzer().analyze(str(tmp_path))

    assert result["total_issues"] >= 1
    assert any(
        issue["code"] == "F401"
        for issue in result["issues"]
    )


def test_bandit_detects_hardcoded_password(tmp_path):
    file = tmp_path / "sample.py"

    file.write_text(
        'password = "supersecret123"\n',
        encoding="utf-8",
    )

    result = BanditAnalyzer().analyze(str(tmp_path))

    assert any(
        issue["code"] == "B105"
        for issue in result["issues"]
    )


def test_perfect_score():
    scorer = CodeScorer()

    result = scorer.calculate(
        {"issues": []},
        {"issues": []},
    )

    assert result["overall_score"] == 100
    assert result["grade"] == "A"


def test_delta_detects_resolved_issue():
    old_report = {
        "scores": {"overall_score": 80},
        "findings": [
            {
                "tool": "ruff",
                "file": "app.py",
                "code": "F401",
                "message": "Unused import",
                "line": 1,
            }
        ],
    }

    new_report = {
        "scores": {"overall_score": 100},
        "findings": [],
    }

    result = CodeLensDelta().compare(
        old_report,
        new_report,
    )

    assert result["summary"]["resolved"] == 1
    assert result["summary"]["introduced"] == 0
    assert result["summary"]["score_change"] == 20