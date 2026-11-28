from __future__ import annotations

import base64
import json
import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app.auth import TokenSettings, TokenVerifier
from app.main import app, get_verifier

SECRET = "test-secret-at-least-32-bytes-long!!"
SETTINGS = TokenSettings(
    issuer="https://auth.example.com", audience="acme-worker", hs256_secret=SECRET
)


@pytest.fixture
def client() -> TestClient:
    app.dependency_overrides[get_verifier] = lambda: TokenVerifier(SETTINGS)
    return TestClient(app)


def token(**overrides: object) -> str:
    now = int(time.time())
    claims = {
        "sub": "u1",
        "iss": SETTINGS.issuer,
        "aud": SETTINGS.audience,
        "iat": now,
        "exp": now + 60,
    }
    claims.update(overrides)
    return jwt.encode(claims, SECRET, algorithm="HS256")


def test_valid_token(client: TestClient) -> None:
    r = client.post(
        "/v1/summarize",
        json={"text": "a b c", "max_words": 2},
        headers={"Authorization": f"Bearer {token()}"},
    )
    assert r.status_code == 200
    assert r.json() == {"summary": "a b"}


@pytest.mark.parametrize(
    "bad",
    [
        {"exp": int(time.time()) - 3600},
        {"aud": "someone-else"},
        {"iss": "https://evil.example.com"},
    ],
)
def test_rejects_expired_or_foreign_tokens(client: TestClient, bad: dict[str, object]) -> None:
    r = client.post(
        "/v1/summarize", json={"text": "x"}, headers={"Authorization": f"Bearer {token(**bad)}"}
    )
    assert r.status_code == 401


def test_rejects_unsigned_token(client: TestClient) -> None:
    def b64(obj: dict[str, object]) -> str:
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=").decode()

    claims = {
        "sub": "u1",
        "iss": SETTINGS.issuer,
        "aud": SETTINGS.audience,
        "exp": int(time.time()) + 60,
    }
    unsigned = f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(claims)}."
    r = client.post(
        "/v1/summarize", json={"text": "x"}, headers={"Authorization": f"Bearer {unsigned}"}
    )
    assert r.status_code == 401


def test_rejects_oversized_body(client: TestClient) -> None:
    r = client.post(
        "/v1/summarize",
        content=b"{}",
        headers={
            "Authorization": f"Bearer {token()}",
            "Content-Length": str(2 * 1024 * 1024),
            "Content-Type": "application/json",
        },
    )
    assert r.status_code == 413


def test_validates_input(client: TestClient) -> None:
    r = client.post(
        "/v1/summarize",
        json={"text": "", "max_words": 0},
        headers={"Authorization": f"Bearer {token()}"},
    )
    assert r.status_code == 422
