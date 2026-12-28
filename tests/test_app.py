from fastapi.testclient import TestClient

from app.main import app
from app.services import quality_gate


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_status():
    response = client.get("/status")
    assert response.status_code == 200
    body = response.json()
    assert body["daily_upload_limit"] == 1
    assert body["default_video_privacy"] == "private"


def test_quality_gate_requires_rights():
    passed, reason = quality_gate(
        "Original AI News Update",
        "This is an original script with enough text to demonstrate the automated quality gate. " * 2,
        False,
    )
    assert passed is False
    assert "Rights" in reason


def test_quality_gate_rejects_claims():
    passed, reason = quality_gate(
        "Original AI Income Update",
        "You are guaranteed to earn from this method. " * 3,
        True,
    )
    assert passed is False
