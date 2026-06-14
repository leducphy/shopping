from datetime import UTC, datetime, timedelta

import jwt
from fastapi.testclient import TestClient

import app.api.v1.endpoints.users as user_endpoints
import app.services.auth_dependencies as auth_dependencies
from app.core.config import get_settings
from app.main import app
from app.repositories.user_repository import UserAlreadyExistsError
from app.services.user_service import create_access_token, hash_password


def user_item(email: str = "test@example.com") -> dict[str, str]:
    return {
        "pk": f"USER#{email}",
        "user_id": "user-123",
        "email": email,
        "password_hash": hash_password("password123"),
        "role": "USER",
        "created_at": "2026-06-11T00:00:00+00:00",
        "updated_at": "2026-06-11T00:00:00+00:00",
    }


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_register_returns_access_token(monkeypatch) -> None:
    client = TestClient(app)
    created_user = user_item()

    def fake_create_user(email: str, password_hash: str) -> dict[str, str]:
        assert email == "test@example.com"
        assert password_hash != "password123"
        return created_user

    monkeypatch.setattr(user_endpoints, "create_user", fake_create_user)

    response = client.post(
        "/auth/register",
        json={"email": " TEST@example.com ", "password": "password123"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 1800
    assert body["user"] == {
        "user_id": "user-123",
        "email": "test@example.com",
        "role": "USER",
        "created_at": "2026-06-11T00:00:00+00:00",
        "updated_at": "2026-06-11T00:00:00+00:00",
    }
    assert "password_hash" not in body["user"]
    assert body["access_token"]


def test_register_duplicate_email_returns_409(monkeypatch) -> None:
    client = TestClient(app)

    def fake_create_user(email: str, password_hash: str) -> dict[str, str]:
        raise UserAlreadyExistsError

    monkeypatch.setattr(user_endpoints, "create_user", fake_create_user)

    response = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "password123"},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Email already exists"}


def test_login_returns_access_token(monkeypatch) -> None:
    client = TestClient(app)
    monkeypatch.setattr(
        user_endpoints, "get_user_by_email", lambda email: user_item(email)
    )

    response = client.post(
        "/auth/login",
        json={"email": "test@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "test@example.com"
    assert body["access_token"]


def test_login_wrong_password_returns_401(monkeypatch) -> None:
    client = TestClient(app)
    monkeypatch.setattr(
        user_endpoints, "get_user_by_email", lambda email: user_item(email)
    )

    response = client.post(
        "/auth/login",
        json={"email": "test@example.com", "password": "wrongpass"},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password"}


def test_me_without_token_returns_401() -> None:
    client = TestClient(app)

    response = client.get("/auth/me")

    assert response.status_code == 401
    assert response.json() == {"detail": "Missing bearer token"}


def test_me_with_valid_token_returns_user(monkeypatch) -> None:
    client = TestClient(app)
    current_user = user_item()
    token, _ = create_access_token(
        user_id=current_user["user_id"],
        email=current_user["email"],
    )

    monkeypatch.setattr(
        auth_dependencies,
        "get_user_by_token_subject",
        lambda user_id, email: current_user,
    )

    response = client.get("/auth/me", headers=auth_headers(token))

    assert response.status_code == 200
    assert response.json() == {
        "user_id": "user-123",
        "email": "test@example.com",
        "role": "USER",
        "created_at": "2026-06-11T00:00:00+00:00",
        "updated_at": "2026-06-11T00:00:00+00:00",
    }


def test_me_with_expired_token_returns_401() -> None:
    client = TestClient(app)
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": "user-123",
            "email": "test@example.com",
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = client.get("/auth/me", headers=auth_headers(token))

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid bearer token"}
