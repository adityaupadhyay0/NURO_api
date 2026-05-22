import pytest
from fastapi.testclient import TestClient
from app import app, get_db
from core.database import User, AnalysisTask, SessionLocal, Campaign
from core.auth import get_password_hash
import json
import uuid

client = TestClient(app)

@pytest.fixture
def mock_user():
    db = SessionLocal()
    username = f"testuser_{uuid.uuid4()}"
    user = User(username=username, hashed_password=get_password_hash("testpass"), role="Marketer")
    db.add(user)
    db.commit()
    db.refresh(user)
    yield user
    db.delete(user)
    db.commit()
    db.close()

@pytest.fixture
def auth_header(mock_user):
    response = client.post("/auth/token", data={"username": mock_user.username, "password": "testpass"})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def completed_task():
    db = SessionLocal()
    campaign_name = f"Test Campaign {uuid.uuid4()}"
    camp = Campaign(name=campaign_name)
    db.add(camp)
    db.commit()

    task_id = str(uuid.uuid4())
    task = AnalysisTask(
        id=task_id,
        campaign_id=camp.id,
        status="completed",
        media_type="text",
        results={"winning_probability": 85},
        ai_advice=json.dumps({"neuro_intelligence": "High attention", "creative_strategy": "Use bright colors"})
    )
    db.add(task)
    db.commit()
    yield task
    db.delete(task)
    db.delete(camp)
    db.commit()
    db.close()

def test_generate_creative_endpoint(auth_header, completed_task):
    # Disable rate limiting for tests
    app.state.limiter.enabled = False

    response = client.post(f"/generate_creative?task_id={completed_task.id}", headers=auth_header)
    assert response.status_code == 200
    data = response.json()
    assert "CinematicStyle" in data
    assert "MidjourneyPrompt" in data
    assert "FluxPrompt" in data

def test_generate_creative_not_ready(auth_header):
    db = SessionLocal()
    task_id = str(uuid.uuid4())
    task = AnalysisTask(id=task_id, status="processing", media_type="text")
    db.add(task)
    db.commit()

    response = client.post(f"/generate_creative?task_id={task_id}", headers=auth_header)
    assert response.status_code == 400
    assert response.json()["detail"] == "Analysis results not ready"

    db.delete(task)
    db.commit()
    db.close()
