import pytest
from fastapi.testclient import TestClient
from app import app
import uuid
import json
from core.database import init_db, SessionLocal, User
from core.auth import get_password_hash

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    init_db()
    db = SessionLocal()
    # Create test user
    test_user = "test_marketer"
    if not db.query(User).filter_by(username=test_user).first():
        db.add(User(username=test_user, hashed_password=get_password_hash("password123"), role="Marketer"))
    db.commit()
    db.close()
    yield

@pytest.fixture
def auth_header():
    # Disable rate limiting for login in tests
    app.state.limiter.enabled = False
    # Login
    response = client.post("/auth/token", data={"username": "test_marketer", "password": "password123"})
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_generate_creative_endpoint(auth_header):
    # Disable rate limiting for tests
    app.state.limiter.enabled = False

    hook = "In just 7 days, watch your wrinkles vanish with our neuro-peptide serum."
    params = {
        "hook": hook,
        "age": "35-44",
        "platform": "Meta",
        "industry": "D2C"
    }

    response = client.post("/generate_creative", params=params, headers=auth_header)
    assert response.status_code == 200
    data = response.json()

    assert "CinematicStyle" in data
    assert "Lighting" in data
    assert "Composition" in data
    assert "VisualMetaphor" in data
    assert "AIPrompt" in data

    # Check default fallback or actual response structure
    if data["CinematicStyle"] == "Professional":
        assert data["AIPrompt"] == f"A professional marketing asset for: {hook}"
