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
    app.state.limiter.enabled = False
    init_db()
    db = SessionLocal()
    if not db.query(User).filter_by(username="gen_marketer").first():
        db.add(User(username="gen_marketer", hashed_password=get_password_hash("marketer123"), role="Marketer"))
    db.commit()
    db.close()
    yield

def get_token(username, password):
    response = client.post("/auth/token", data={"username": username, "password": password})
    return response.json()["access_token"]

@patch("agents.specialized_agents.genai.GenerativeModel")
def test_imagine_asset_logic(mock_model):
    from agents.specialized_agents import CreativeStrategist

    mock_instance = mock_model.return_value
    mock_instance.generate_content.return_value.text = "Visual Brief: Cinematic Lighting, Metaphor: Power"

    with patch("agents.specialized_agents.GEMINI_API_KEY", "fake_key"):
        strategist = CreativeStrategist()
        brief = strategist.imagine_asset("Hook", "Strategy")

    assert "Visual Brief" in brief
    mock_instance.generate_content.assert_called()

def test_generate_creative_endpoint():
    token = get_token("gen_marketer", "marketer123")

    # Mocking the strategist in app.brain
    with patch("app.brain.strategist.imagine_asset") as mock_imagine:
        mock_imagine.return_value = "Detailed AI Creative Brief"

        response = client.post(
            "/generate_creative",
            params={
                "hook": "Stop scrolling and look!",
                "strategy": "High urgency and contrast",
                "style_preset": "Cyberpunk",
                "lighting": "Neon"
            },
            headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 200
    assert response.json()["creative_brief"] == "Detailed AI Creative Brief"
    mock_imagine.assert_called_with("Stop scrolling and look!", "High urgency and contrast", style_params={"preset": "Cyberpunk", "lighting": "Neon"})
