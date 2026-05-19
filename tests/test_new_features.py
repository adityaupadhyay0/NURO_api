import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch
import os
import sys

# Ensure the root directory is in sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from core.database import init_db, SessionLocal, User
from core.auth import get_password_hash

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_db()
    db = SessionLocal()
    # Create test users
    if not db.query(User).filter_by(username="marketer_test").first():
        db.add(User(username="marketer_test", hashed_password=get_password_hash("test123"), role="Marketer"))
    db.commit()
    db.close()
    yield

def get_token(username, password):
    response = client.post("/auth/token", data={"username": username, "password": password})
    return response.json()["access_token"]

@patch("app.brain")
def test_brain_chat_mocked(mock_brain):
    token = get_token("marketer_test", "test123")
    mock_brain.process_goal = MagicMock(side_effect=lambda x: {"response": f"Report for {x}", "involved_agents": ["Neuro-Analyst"]})

    # We need to use async mock for process_goal because it's awaited in app.py
    async def async_mock(goal):
        return {"response": f"Report for {goal}", "involved_agents": ["Neuro-Analyst"]}

    mock_brain.process_goal = async_mock

    response = client.post(
        "/brain/chat",
        params={"goal": "Beat my competitor"},
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert "response" in data
    assert "Beat my competitor" in data["response"]
    assert "involved_agents" in data

@patch("app.brain")
def test_generate_creative_mocked(mock_brain):
    token = get_token("marketer_test", "test123")
    mock_brain.strategist.imagine_asset.return_value = "Cinematic shot of a luxury watch"

    response = client.post(
        "/generate_creative",
        params={"hook": "Time is the ultimate luxury"},
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    data = response.json()
    assert data["visual_prompt"] == "Cinematic shot of a luxury watch"
