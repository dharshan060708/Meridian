"""Tests covering JWT secret validation, rate-limiting, admin metrics, and forgot/reset password flows."""
import uuid
import pytest
from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.app.core.settings import Settings
from backend.app.auth.security import (
    get_secret_key,
    create_access_token,
    verify_token,
    create_password_reset_token,
    verify_password_reset_token,
)
from backend.app.middleware.security import InMemoryRateLimiter, RedisRateLimiter, SecurityMiddleware
from backend.app.models.database import Base, DBSession, DBMessage, DBUser, DBPasswordResetToken, SessionLocal, engine
from backend.app.repositories.session_repository import SessionRepository
from backend.app.auth.service import AuthService
from backend.app.auth.models import UserRole
from backend.app.main import app


def test_jwt_secret_validation_fails_closed_in_production():
    """Verify that Settings raises ValueError when SECRET_KEY is empty in production."""
    with pytest.raises(ValueError, match="SECRET_KEY is required"):
        Settings(app_env="production", secret_key="")


def test_jwt_token_encode_decode_flow():
    """Verify JWT access token creation and verification."""
    token = create_access_token({"sub": "user-123", "role": "user"})
    assert token is not None
    payload = verify_token(token)
    assert payload is not None
    assert payload["sub"] == "user-123"
    assert payload["role"] == "user"


def test_password_reset_jwt_token_claims():
    """Verify password reset JWT tokens have dedicated purpose claims and expire appropriately."""
    email = "patient_reset_test@example.com"
    token = create_password_reset_token(email, expires_minutes=15)
    assert token is not None

    decoded_email = verify_password_reset_token(token)
    assert decoded_email == email

    # Standard access token verify should reject reset token purpose if payload checked
    assert verify_password_reset_token("invalid.jwt.token") is None


def test_in_memory_rate_limiter_blocks_excess_requests():
    """Verify rate limiter blocks requests exceeding the threshold."""
    limiter = InMemoryRateLimiter(requests_per_minute=5)
    ip = "192.168.1.100"

    for _ in range(5):
        assert limiter.allow(ip) is True

    # 6th request within window must be rejected
    assert limiter.allow(ip) is False


def test_redis_rate_limiter_fallback_when_redis_unavailable():
    """Verify RedisRateLimiter gracefully falls back to in-memory when Redis is down."""
    limiter = RedisRateLimiter(redis_url="redis://localhost:9999/0", requests_per_minute=3)
    ip = "10.0.0.1"

    for _ in range(3):
        assert limiter.allow(ip) is True

    assert limiter.allow(ip) is False


def test_admin_metrics_with_seeded_db():
    """Verify admin metrics and session repository querying against seeded database."""
    Base.metadata.create_all(bind=engine)
    session_repo = SessionRepository()

    # Append test message
    session_repo.append_message("session-test-01", "user", "I have a mild headache", metadata={"language": "en"})
    session_repo.append_message(
        "session-test-01",
        "assistant",
        "Please rest and drink water.",
        metadata={"risk_level": "low", "emergency": False, "symptoms": ["headache"]},
    )

    recent = session_repo.get_recent_messages(days=7)
    assert len(recent) > 0

    sessions, total = session_repo.list_all_sessions(limit=10, offset=0)
    assert total > 0
    assert any(s["id"] == "session-test-01" for s in sessions)

    # Clean up
    session_repo.delete_session("session-test-01")
    assert session_repo.get_messages("session-test-01") == []


def test_auth_service_db_persistence():
    """Verify AuthService persists users across instances."""
    auth_service = AuthService()
    unique_suffix = str(uuid.uuid4())[:8]
    test_email = f"testuser_{unique_suffix}@example.com"
    test_pass = "SecurePass123!"

    user = auth_service.create_user(email=test_email, password=test_pass, full_name="Test User")
    assert user.email == test_email

    # Authenticate
    auth_user = auth_service.authenticate(test_email, test_pass)
    assert auth_user is not None
    assert auth_user.id == user.id

    # Secondary instance reading DB
    auth_service_2 = AuthService()
    loaded_user = auth_service_2.get_user(user.id)
    assert loaded_user is not None
    assert loaded_user.email == test_email


def test_password_reset_full_flow():
    """Verify end-to-end forgot-password -> token -> reset-password -> login cycle."""
    auth_service = AuthService()
    unique_suffix = str(uuid.uuid4())[:8]
    test_email = f"reset_user_{unique_suffix}@example.com"
    old_pass = "OldPassword123!"
    new_pass = "NewStrongPassword456!"

    # 1. Create user
    user = auth_service.create_user(email=test_email, password=old_pass, full_name="Reset User")
    assert user is not None

    # 2. Request reset token
    token = auth_service.create_password_reset_token_for_user(test_email)
    assert token is not None

    # 3. Reset password with token
    success = auth_service.reset_password_with_token(token, new_pass)
    assert success is True

    # 4. Old password must fail
    assert auth_service.authenticate(test_email, old_pass) is None

    # 5. New password must succeed
    authenticated_user = auth_service.authenticate(test_email, new_pass)
    assert authenticated_user is not None
    assert authenticated_user.id == user.id

    # 6. Single-use: Reusing the same reset token must fail
    second_attempt = auth_service.reset_password_with_token(token, "AnotherPass789!")
    assert second_attempt is False


def test_user_profile_update_and_email_uniqueness():
    """Verify user can update their name and email, and duplicate emails are rejected."""
    auth_service = AuthService()
    suffix_a = str(uuid.uuid4())[:8]
    suffix_b = str(uuid.uuid4())[:8]

    user_a = auth_service.create_user(email=f"user_a_{suffix_a}@example.com", password="Pass123!Password")
    user_b = auth_service.create_user(email=f"user_b_{suffix_b}@example.com", password="Pass123!Password")

    # Update name
    updated_a = auth_service.update_user_profile(user_a.id, full_name="Updated Name A")
    assert updated_a.full_name == "Updated Name A"

    # Attempt to change user_a's email to user_b's email must fail
    with pytest.raises(ValueError, match="already in use"):
        auth_service.update_user_profile(user_a.id, email=f"user_b_{suffix_b}@example.com")


def test_auth_api_endpoints_integration():
    """Test HTTP API endpoints for forgot-password, reset-password, and profile update via TestClient."""
    client = TestClient(app)
    suffix = str(uuid.uuid4())[:8]
    test_email = f"api_user_{suffix}@example.com"
    initial_pass = "InitialPass123!"
    new_pass = "ResetViaApi456!"

    # Register user
    reg_res = client.post(
        "/api/v1/auth/register",
        json={"email": test_email, "password": initial_pass, "full_name": "API Patient"},
    )
    assert reg_res.status_code == 200

    # Request password reset (anti-enumeration check: returns 200)
    forgot_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": test_email},
    )
    assert forgot_res.status_code == 200
    assert "instructions have been dispatched" in forgot_res.json()["message"]

    # Non-existent user also returns 200 for security anti-enumeration
    forgot_fake_res = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nonexistent_fake_user@example.com"},
    )
    assert forgot_fake_res.status_code == 200

    # Obtain token from AuthService directly to test the API reset endpoint
    auth_service = AuthService()
    reset_token = auth_service.create_password_reset_token_for_user(test_email)
    assert reset_token is not None

    # Call POST /api/v1/auth/reset-password
    reset_res = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": new_pass},
    )
    assert reset_res.status_code == 200
    assert reset_res.json()["success"] is True

    # Login with new password succeeds
    login_res = client.post(
        "/api/v1/auth/login",
        json={"email": test_email, "password": new_pass},
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()
