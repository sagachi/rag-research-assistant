import os
from datetime import datetime

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "auth-cookie-tests-secret-key")

from fastapi import FastAPI
from fastapi.testclient import TestClient
from types import SimpleNamespace

from app.core.config import settings
from app.core.limiter import limiter
from app.models.database import get_db
from app.routers import auth


class FakeQuery:
    def filter(self, *conditions):
        return self

    def first(self):
        return SimpleNamespace(
            id=12,
            email="eval@example.com",
            hashed_password="test-hash",
            created_at=datetime.utcnow(),
        )


class FakeDB:
    def query(self, model):
        return FakeQuery()


def test_login_cookie_max_age_uses_access_token_expiry(monkeypatch):
    monkeypatch.setattr(auth, "verify_password", lambda password, hashed: True)
    monkeypatch.setattr(auth, "create_access_token", lambda data: "test-token")
    monkeypatch.setattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 37)

    app = FastAPI()
    app.state.limiter = limiter
    app.include_router(auth.router)
    app.dependency_overrides[get_db] = FakeDB

    response = TestClient(app).post(
        "/auth/login",
        json={"email": "eval@example.com", "password": "correct-horse"},
    )

    assert response.status_code == 200
    cookie = response.headers["set-cookie"]
    assert "max-age=2220" in cookie.lower()
