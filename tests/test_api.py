from fastapi.testclient import TestClient

from backend.main import app


client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["name"] == "CodeLens-AI"


def test_health():
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_invalid_request():
    response = client.post(
        "/api/analyze",
        json={"github_url": "invalid"},
    )

    assert response.status_code == 422


def test_missing_analysis():
    response = client.get("/api/history/999999999")

    assert response.status_code == 404