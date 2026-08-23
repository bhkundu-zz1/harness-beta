import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# Helper to reset in-memory DB between tests
from app.routers.auth import _db, User

@pytest.fixture(autouse=True)
def clear_db():
    _db.clear()
    yield
    _db.clear()

def test_email_uniqueness_case_insensitive():
    r1 = client.post("/api/v1/auth/register", json={"email": "Test@Example.com", "password": "Astrong1!"})
    assert r1.status_code == 200
    r2 = client.post("/api/v1/auth/register", json={"email": "test@example.com", "password": "Another1!"})
    assert r2.status_code == 200
    # second should error because email exists
    assert r2.json().get("error") == "Email already registered"

def test_password_strength_validator():
    # weak password missing special char
    resp = client.post("/api/v1/auth/register", json={"email": "user2@example.com", "password": "WeakPass1"})
    assert resp.json().get("error") == "Weak password"

def test_activation_flow():
    r = client.post("/api/v1/auth/register", json={"email": "active@example.com", "password": "Strong1!"})
    # capture token from printed output? we can't
    # Instead fetch directly from in-memory db
    user = _db[0]
    assert user.status == "pending_activation"
    activate_resp = client.get(f"/api/v1/auth/activate?token={user.activation_token}")
    assert activate_resp.json().get("message") == "Account activated"
    assert user.status == "active"
    assert "reader" in user.roles
    # token reuse fails
    r2 = client.get(f"/api/v1/auth/activate?token={user.activation_token}")
    assert r2.json().get("error") == "Invalid or expired token"
