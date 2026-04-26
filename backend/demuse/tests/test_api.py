from fastapi.testclient import TestClient

from demuse.main import app


def test_create_job_requires_song_name() -> None:
    client = TestClient(app)
    response = client.post("/api/analysis-jobs", json={"song_name": "   "})
    assert response.status_code == 422


def test_create_job_accepts_metadata_and_returns_job_id() -> None:
    client = TestClient(app)
    response = client.post(
        "/api/analysis-jobs",
        json={"song_name": " 晴天 ", "singer": " 周杰伦 ", "writer": ""},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "queued"
    assert payload["llm_provider"] in {"mock", "ollama"}
    assert payload["song_name"] == "晴天"
    assert payload["singer"] == "周杰伦"
    assert payload["writer"] is None
    assert "job_id" in payload
