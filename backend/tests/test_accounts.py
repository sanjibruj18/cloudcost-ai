"""Tests for password hashing, login tokens and account storage (in-memory fake database)."""
from datetime import datetime, timedelta, timezone

import jwt
import mongomock
import pytest
from pymongo.errors import DuplicateKeyError

from backend.app.core.config import Settings
from backend.app.core.security import (
    AuthNotConfigured,
    InvalidToken,
    create_access_token,
    decode_access_token,
    hash_password,
    password_problems,
    verify_password,
    waste_time_like_a_login,
)
from backend.app.db import users as users_module
from backend.app.db.mongo import COMPANIES, USERS, ensure_indexes
from backend.app.db.users import (
    EmailAlreadyRegistered,
    create_company_with_admin,
    find_user_by_email,
    get_company,
    get_user,
    normalize_email,
    public_user,
    record_login,
)

SECRET = "a-test-secret-that-is-long-enough-0123456789"


def settings(**values):
    return Settings(_env_file=None, jwt_secret=SECRET, **values)


@pytest.fixture
def db():
    database = mongomock.MongoClient()["accounts_test"]
    ensure_indexes(database)
    return database


# ---------------------------------------------------------------- passwords ----
def test_hash_is_argon2_and_not_plain_text():
    hashed = hash_password("correct horse battery")
    assert hashed.startswith("$argon2id$")
    assert "correct horse battery" not in hashed


def test_hashes_are_salted():
    assert hash_password("same-password") != hash_password("same-password")


def test_verify_password():
    hashed = hash_password("right-password")
    assert verify_password("right-password", hashed) is True
    assert verify_password("wrong-password", hashed) is False
    assert verify_password("", hashed) is False


def test_verify_rejects_a_garbage_hash():
    assert verify_password("anything", "not-a-hash") is False
    assert verify_password("anything", "") is False


def test_password_problems():
    assert password_problems("long-enough-1") == []
    assert len(password_problems("short")) == 1
    assert len(password_problems("x" * 129)) == 1
    assert any("only of spaces" in p for p in password_problems(" " * 10))


def test_timing_helper_runs():
    assert waste_time_like_a_login("whatever") is None


# ------------------------------------------------------------------- tokens ----
def test_token_needs_a_long_secret():
    for secret in ("", "too-short"):
        weak = Settings(_env_file=None, jwt_secret=secret)
        with pytest.raises(AuthNotConfigured):
            create_access_token("us_0001", "co_0001", "admin", weak)
        with pytest.raises(AuthNotConfigured):
            decode_access_token("anything", weak)


def test_token_round_trip():
    config = settings()
    token = create_access_token("us_0001", "co_0001", "admin", config)
    payload = decode_access_token(token, config)
    assert payload["sub"] == "us_0001" and payload["cid"] == "co_0001" and payload["role"] == "admin"
    assert payload["exp"] - payload["iat"] == 60 * 60


def test_expired_token_is_rejected():
    config = settings()
    old = datetime.now(timezone.utc) - timedelta(hours=2)
    token = create_access_token("us_0001", "co_0001", "admin", config, now=old)
    with pytest.raises(InvalidToken):
        decode_access_token(token, config)


def test_tampered_token_is_rejected():
    config = settings()
    token = create_access_token("us_0001", "co_0001", "admin", config)
    changed = "A" if token[-2] != "A" else "B"
    with pytest.raises(InvalidToken):
        decode_access_token(token[:-2] + changed + token[-1], config)


def test_token_from_another_secret_is_rejected():
    other = Settings(_env_file=None, jwt_secret="another-secret-that-is-also-long-enough-123")
    token = create_access_token("us_0001", "co_0001", "admin", other)
    with pytest.raises(InvalidToken):
        decode_access_token(token, settings())


def test_unsigned_token_is_rejected():
    payload = {"sub": "us_0001", "cid": "co_0001", "role": "admin",
               "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp())}
    unsigned = jwt.encode(payload, "", algorithm="none")
    with pytest.raises(InvalidToken):
        decode_access_token(unsigned, settings())


def test_garbage_token_is_rejected():
    with pytest.raises(InvalidToken):
        decode_access_token("not.a.token", settings())


# --------------------------------------------------------------- storage ----
def test_normalize_email():
    assert normalize_email("  Alice@Example.COM ") == "alice@example.com"
    assert normalize_email("") == ""


def test_create_company_with_admin(db):
    company, user = create_company_with_admin(db, "  Acme Ltd ", " Alice ", "Alice@Example.com", hash_password("pw-12345"))
    assert company["company_id"] == "co_0001" and company["name"] == "Acme Ltd"
    assert user["user_id"] == "us_0001" and user["company_id"] == "co_0001"
    assert user["role"] == "admin" and user["name"] == "Alice"
    assert user["email"] == "alice@example.com" and user["last_login_at"] is None
    assert db[COMPANIES].count_documents({}) == 1 and db[USERS].count_documents({}) == 1


def test_ids_are_sequential(db):
    create_company_with_admin(db, "A", "Ann", "a@example.com", "h")
    company, user = create_company_with_admin(db, "B", "Bob", "b@example.com", "h")
    assert company["company_id"] == "co_0002" and user["user_id"] == "us_0002"


def test_duplicate_email_is_rejected_case_insensitively(db):
    create_company_with_admin(db, "A", "Ann", "ann@example.com", "h")
    with pytest.raises(EmailAlreadyRegistered):
        create_company_with_admin(db, "B", "Other", "ANN@Example.com", "h")
    assert db[COMPANIES].count_documents({}) == 1 and db[USERS].count_documents({}) == 1


def test_email_lookup_is_case_insensitive(db):
    create_company_with_admin(db, "A", "Ann", "ann@example.com", "h")
    assert find_user_by_email(db, "  ANN@example.com ")["user_id"] == "us_0001"
    assert find_user_by_email(db, "nobody@example.com") is None


def test_password_is_never_stored_in_plain_text(db):
    create_company_with_admin(db, "A", "Ann", "ann@example.com", hash_password("my-secret-pw"))
    raw = db[USERS].find_one({})
    assert "my-secret-pw" not in str(raw)
    assert raw["password_hash"].startswith("$argon2id$")


def test_public_user_hides_the_hash(db):
    _, user = create_company_with_admin(db, "A", "Ann", "ann@example.com", "secret-hash")
    shown = public_user(user)
    assert "password_hash" not in shown and shown["email"] == "ann@example.com"


def test_record_login(db):
    _, user = create_company_with_admin(db, "A", "Ann", "ann@example.com", "h")
    record_login(db, user["user_id"])
    assert get_user(db, user["user_id"])["last_login_at"] is not None


def test_get_user_and_company(db):
    company, user = create_company_with_admin(db, "A", "Ann", "ann@example.com", "h")
    assert get_company(db, company["company_id"])["name"] == "A"
    assert get_user(db, user["user_id"])["name"] == "Ann"
    assert get_user(db, "us_9999") is None and get_company(db, "co_9999") is None


def test_indexes_are_created(db):
    assert "email_unique" in db[USERS].index_information()
    with pytest.raises(DuplicateKeyError):
        db[USERS].insert_one({"email": "same@example.com"})
        db[USERS].insert_one({"email": "same@example.com"})


def test_race_on_email_rolls_back_the_company(db, monkeypatch):
    create_company_with_admin(db, "A", "Ann", "ann@example.com", "h")
    # pretend the pre-check missed the existing user (two requests at the same moment)
    monkeypatch.setattr(users_module, "find_user_by_email", lambda database, email: None)
    with pytest.raises(EmailAlreadyRegistered):
        create_company_with_admin(db, "B", "Other", "ann@example.com", "h")
    assert db[COMPANIES].count_documents({}) == 1      # the second company was removed again