"""Password hashing (Argon2) and signed login tokens (JWT).

Passwords are never stored or logged; only the Argon2 hash is kept. Tokens are signed with
JWT_SECRET (HS256 only) and expire after ACCESS_TOKEN_MINUTES.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

ALGORITHM = "HS256"
MIN_SECRET_LENGTH = 32
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128

_hasher = PasswordHasher()
_dummy_hash: Optional[str] = None


class AuthNotConfigured(RuntimeError):
    """JWT_SECRET is missing or too short."""


class InvalidToken(Exception):
    """The token is malformed, expired, or was not signed with our secret."""


# --------------------------------------------------------------- passwords ----
def password_problems(password: str) -> list[str]:
    """Reasons a password is not acceptable (an empty list means it is fine)."""
    problems = []
    if len(password) < MIN_PASSWORD_LENGTH:
        problems.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if len(password) > MAX_PASSWORD_LENGTH:
        problems.append(f"Password must be at most {MAX_PASSWORD_LENGTH} characters long.")
    if password and not password.strip():
        problems.append("Password must not consist only of spaces.")
    return problems


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """True only if the password matches the hash. Never raises for a wrong password."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def waste_time_like_a_login(password: str) -> None:
    """Do the same work as a real password check (used when the email is unknown), so the
    response time does not reveal whether an account exists."""
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = _hasher.hash("not-a-real-password")
    verify_password(password, _dummy_hash)


# ------------------------------------------------------------------ tokens ----
def _secret(settings) -> str:
    secret = settings.jwt_secret or ""
    if len(secret) < MIN_SECRET_LENGTH:
        raise AuthNotConfigured(
            f"JWT_SECRET is not set or is shorter than {MIN_SECRET_LENGTH} characters. "
            "Add a long random value to your .env file."
        )
    return secret


def create_access_token(user_id: str, company_id: str, role: str, settings,
                       now: Optional[datetime] = None) -> str:
    secret = _secret(settings)
    now = now or datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "cid": company_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def decode_access_token(token: str, settings) -> dict:
    """The token's payload, or InvalidToken. Only HS256 tokens signed with our secret pass."""
    secret = _secret(settings)
    try:
        return jwt.decode(token, secret, algorithms=[ALGORITHM], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError as exc:
        raise InvalidToken("Invalid or expired token.") from exc