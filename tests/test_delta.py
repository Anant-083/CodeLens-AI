from backend.services.delta import CodeLensDelta


def make_finding(code, message):
    return {
        "tool": "ruff",
        "file": "app.py",
        "code": code,
        "message": message,
        "line": 1,
    }


def test_identical_reports():
    finding = make_finding("F401", "Unused import")

    report = {
        "scores": {"overall_score": 90},
        "findings": [finding],
    }

    result = CodeLensDelta().compare(report, report)

    assert result["summary"]["resolved"] == 0
    assert result["summary"]["introduced"] == 0
    assert result["summary"]["unchanged"] == 1


def test_new_issue():
    old_report = {
        "scores": {"overall_score": 100},
        "findings": [],
    }

    new_report = {
        "scores": {"overall_score": 98},
        "findings": [
            make_finding("F401", "Unused import")
        ],
    }

    result = CodeLensDelta().compare(
        old_report,
        new_report,
    )

    assert result["summary"]["introduced"] == 1
    assert result["summary"]["score_change"] == -2


def test_resolved_issue():
    old_report = {
        "scores": {"overall_score": 98},
        "findings": [
            make_finding("F401", "Unused import")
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