"""Security unit tests for scrypt hashing, HS256 JWT, and RBAC guards."""

import time

import pytest

from app.core.errors import AppError, ForbiddenError
from app.core.security import (
    ActorContext,
    create_access_token,
    decode_access_token,
    generate_one_time_token,
    hash_password,
    hash_token,
    require_role,
    verify_password,
)


def test_scrypt_password_hash_unique_salt_and_verify():
    h1 = hash_password("StrongPass@123")
    h2 = hash_password("StrongPass@123")
    assert h1 != h2  # unique random salt
    assert verify_password("StrongPass@123", h1) is True
    assert verify_password("WrongPass@123", h1) is False
    assert verify_password("StrongPass@123", "not-a-valid-hash") is False


def test_jwt_roundtrip_and_tamper_rejection():
    token = create_access_token(user_id=7, role="student", email="a@demo.local")
    payload = decode_access_token(token)
    assert payload["sub"] == "7"
    assert payload["role"] == "student"
    assert payload["email"] == "a@demo.local"
    assert payload["exp"] > int(time.time())

    # Tamper with signature
    bad = token[:-2] + ("AA" if not token.endswith("AA") else "BB")
    with pytest.raises(AppError) as exc:
        decode_access_token(bad)
    assert exc.value.status_code == 401


def test_one_time_token_hash_matches():
    raw, hashed = generate_one_time_token()
    assert raw != hashed
    assert hash_token(raw) == hashed
    assert len(hashed) == 64


def test_require_role_enforces_401_and_403():
    with pytest.raises(AppError) as unauth:
        require_role(ActorContext(user_id=None, role=None), "admin")
    assert unauth.value.status_code == 401

    with pytest.raises(ForbiddenError) as forb:
        require_role(ActorContext(user_id=1, role="student"), "employer", "admin")
    assert forb.value.status_code == 403

    ok = require_role(ActorContext(user_id=2, role="admin"), "admin")
    assert ok.role == "admin"
