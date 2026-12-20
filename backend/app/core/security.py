"""Authentication & RBAC security module for st.GigHouse.

Uses:
- Python stdlib scrypt password hashing with random per-user 16-byte salt.
- Standards-compliant HS256 JWT access tokens signed with HMAC-SHA256.
- SHA-256 hashing for email-verification & password-reset tokens stored in MySQL.
- Strict FastAPI Bearer-token actor resolution (no unauthenticated header spoofing).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass

from fastapi import Depends, Header, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError, ForbiddenError
from app.models.entities import User

ALLOWED_ROLES = {"student", "employer", "admin"}


@dataclass(frozen=True)
class ActorContext:
    user_id: int | None
    role: str | None
    email: str | None = None


# --- Password Hashing (scrypt) ---


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not stored_hash or not stored_hash.startswith("scrypt$"):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 3:
        return False
    try:
        salt = bytes.fromhex(parts[1])
        expected = bytes.fromhex(parts[2])
    except ValueError:
        return False
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return hmac.compare_digest(derived, expected)


# --- Opaque One-Time Token Hashing ---


def generate_one_time_token() -> tuple[str, str]:
    """Return (raw_token, sha256_hex_hash). Store only the hash in the DB."""
    raw = secrets.token_urlsafe(32)
    return raw, hash_token(raw)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


# --- HS256 JWT Encoding / Decoding (Zero Extra Native Dependencies) ---


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def create_access_token(*, user_id: int, role: str, email: str) -> str:
    settings = get_settings()
    now = int(time.time())
    exp = now + settings.access_token_expire_minutes * 60
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": str(user_id), "role": role, "email": email, "iat": now, "exp": exp}
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(
        settings.jwt_secret_key.encode("utf-8"), signing_input, hashlib.sha256
    ).digest()
    return f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    parts = token.split(".")
    if len(parts) != 3:
        raise AppError("UNAUTHORIZED", "Invalid authentication token.", status_code=401)
    h_b64, p_b64, s_b64 = parts
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    expected_sig = hmac.new(
        settings.jwt_secret_key.encode("utf-8"), signing_input, hashlib.sha256
    ).digest()
    try:
        actual_sig = _b64url_decode(s_b64)
    except Exception as exc:
        raise AppError("UNAUTHORIZED", "Malformed token signature.", status_code=401) from exc
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise AppError("UNAUTHORIZED", "Invalid token signature.", status_code=401)
    try:
        payload = json.loads(_b64url_decode(p_b64).decode("utf-8"))
    except Exception as exc:
        raise AppError("UNAUTHORIZED", "Malformed token payload.", status_code=401) from exc
    exp = payload.get("exp")
    if not isinstance(exp, int) or exp < int(time.time()):
        raise AppError("TOKEN_EXPIRED", "Session expired. Please sign in again.", status_code=401)
    return payload


# --- FastAPI Dependencies ---


def get_actor(
    authorization: str | None = Header(default=None, alias="Authorization"),
    db: Session = Depends(get_db),
) -> ActorContext:
    """Resolve authenticated actor strictly from Authorization: Bearer <JWT>."""
    if not authorization:
        return ActorContext(user_id=None, role=None)
    if not authorization.startswith("Bearer "):
        raise AppError("UNAUTHORIZED", "Expected Bearer token.", status_code=401)
    token = authorization[7:].strip()
    if not token:
        raise AppError("UNAUTHORIZED", "Empty Bearer token.", status_code=401)
    payload = decode_access_token(token)
    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise AppError("UNAUTHORIZED", "Invalid token subject.", status_code=401) from exc

    user = db.get(User, user_id)
    if user is None:
        raise AppError("UNAUTHORIZED", "Account no longer exists.", status_code=401)
    if not user.is_active:
        raise ForbiddenError("This account has been deactivated by an administrator.")
    return ActorContext(user_id=user.id, role=user.role, email=user.email)


def require_role(actor: ActorContext, *allowed: str) -> ActorContext:
    if actor.user_id is None or actor.role is None:
        raise AppError("UNAUTHORIZED", "Authentication required. Please sign in.", status_code=401)
    if actor.role not in allowed:
        raise ForbiddenError(
            f"Access denied. Requires role in {sorted(allowed)} (current: {actor.role})."
        )
    return actor


# --- Lightweight In-Memory Sliding-Window Rate Limiter ---

_RATE_LOCK = threading.Lock()
_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)


def check_rate_limit(
    request: Request,
    *,
    scope: str,
    max_requests: int,
    window_seconds: int,
) -> None:
    """Enforce a per-client-IP sliding-window rate limit (429 Too Many Requests)."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"{scope}:{client_ip}"
    now = time.monotonic()
    cutoff = now - window_seconds
    with _RATE_LOCK:
        bucket = _RATE_BUCKETS[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise AppError(
                "RATE_LIMITED",
                "Too many requests. Please wait a moment and try again.",
                status_code=429,
            )
        bucket.append(now)


def reset_rate_limits() -> None:
    """Clear in-memory rate-limit counters (intended for isolated test runs)."""
    with _RATE_LOCK:
        _RATE_BUCKETS.clear()
