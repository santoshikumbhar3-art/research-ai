import time

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.security import verify_cognito_token

POOL, CLIENT, REGION = "ap-south-1_TEST", "client123", "ap-south-1"
ISS = f"https://cognito-idp.{REGION}.amazonaws.com/{POOL}"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def tok(key=KEY, **over):
    claims = {"sub": "user-1", "iss": ISS, "token_use": "access", "client_id": CLIENT, "exp": int(time.time()) + 600}
    claims.update(over)
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, key, algorithm="RS256")


@pytest.fixture
def cfg(tmp_path):
    return Settings(auth_mode="cognito", cognito_user_pool_id=POOL, cognito_client_id=CLIENT, data_dir=tmp_path)


getter = lambda t: KEY.public_key()  # stands in for the JWKS lookup (no network in tests)


def test_valid_token(cfg):
    assert verify_cognito_token(tok(), cfg, getter) == "user-1"
    assert verify_cognito_token(tok(token_use="id", client_id=None, aud=CLIENT), cfg, getter) == "user-1"


@pytest.mark.parametrize("over", [{"exp": 1}, {"iss": "https://evil"}, {"client_id": "other"}, {"token_use": "refresh"}])
def test_bad_claims_rejected(cfg, over):
    with pytest.raises(HTTPException) as e:
        verify_cognito_token(tok(**over), cfg, getter)
    assert e.value.status_code == 401


def test_wrong_signature_rejected(cfg):
    with pytest.raises(HTTPException):
        verify_cognito_token(tok(key=OTHER), cfg, getter)


def test_api_requires_bearer_in_cognito_mode(cfg):
    c = TestClient(create_app(cfg, key_getter=getter))
    assert c.get("/api/documents").status_code == 401
    assert c.get("/api/documents", headers={"Authorization": "Bearer junk"}).status_code == 401
    assert c.get("/api/documents", headers={"Authorization": f"Bearer {tok()}"}).status_code == 200
    assert c.get("/api/health").status_code == 200


def test_cognito_mode_requires_config(tmp_path):
    with pytest.raises(RuntimeError):
        create_app(Settings(auth_mode="cognito", data_dir=tmp_path))
