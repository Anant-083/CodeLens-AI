from backend.services.ai_analyzer import AIAnalyzer


def test_ai_disabled(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    analyzer = AIAnalyzer()
    analyzer.api_key = ""
    analyzer.enabled = False

    result = analyzer.explain_findings([])

    assert result["enabled"] is False


def test_sensitive_text_redaction():
    text = "password=supersecret123"

    result = AIAnalyzer.sanitize_text(text)

    assert "supersecret123" not in result


def test_ai_without_findings(monkeypatch):
    analyzer = AIAnalyzer()

    analyzer.enabled = True

    result = analyzer.explain_findings([])

    assert result["explanation"] is None