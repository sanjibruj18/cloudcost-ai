"""Companies and users (accounts).

Collections:
  companies  one document per company (company_id: co_0001, co_0002, ...)
  users      one document per user (user_id: us_0001, ...). The email is stored in lower case
             and is unique. Passwords are stored ONLY as Argon2 hashes.
"""
from datetime import datetime, timezone
from typing import Optional

from pymongo import ReturnDocument
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from backend.app.db.mongo import COMPANIES, COUNTERS, USERS


class EmailAlreadyRegistered(ValueError):
    """An account with this email address already exists."""


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def _next_id(db: Database, counter: str, prefix: str) -> str:
    doc = db[COUNTERS].find_one_and_update(
        {"_id": counter}, {"$inc": {"seq": 1}}, upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return f"{prefix}_{doc['seq']:04d}"


def find_user_by_email(db: Database, email: str) -> Optional[dict]:
    return db[USERS].find_one({"email": normalize_email(email)}, {"_id": 0})


def get_user(db: Database, user_id: str) -> Optional[dict]:
    return db[USERS].find_one({"user_id": user_id}, {"_id": 0})


def get_company(db: Database, company_id: str) -> Optional[dict]:
    return db[COMPANIES].find_one({"company_id": company_id}, {"_id": 0})


def create_company_with_admin(db: Database, company_name: str, admin_name: str,
                              email: str, password_hash: str) -> tuple[dict, dict]:
    """Create a company and its first user (role 'admin'). Returns (company, user).

    Raises EmailAlreadyRegistered if the email is taken. If the user cannot be saved, the
    company record is removed again, so nothing half-finished is left behind.
    """
    email = normalize_email(email)
    if find_user_by_email(db, email) is not None:
        raise EmailAlreadyRegistered("An account with this email address already exists.")

    now = datetime.now(timezone.utc)
    company = {
        "company_id": _next_id(db, "company", "co"),
        "name": company_name.strip(),
        "created_at": now,
    }
    db[COMPANIES].insert_one(dict(company))

    user = {
        "user_id": _next_id(db, "user", "us"),
        "company_id": company["company_id"],
        "name": admin_name.strip(),
        "email": email,
        "password_hash": password_hash,
        "role": "admin",
        "created_at": now,
        "last_login_at": None,
    }
    try:
        db[USERS].insert_one(dict(user))
    except DuplicateKeyError:
        db[COMPANIES].delete_one({"company_id": company["company_id"]})
        raise EmailAlreadyRegistered("An account with this email address already exists.") from None
    except Exception:
        db[COMPANIES].delete_one({"company_id": company["company_id"]})
        raise
    return company, user


def record_login(db: Database, user_id: str) -> None:
    db[USERS].update_one({"user_id": user_id}, {"$set": {"last_login_at": datetime.now(timezone.utc)}})


def public_user(user: dict) -> dict:
    """The user without the password hash (safe to return to a client)."""
    return {key: value for key, value in user.items() if key != "password_hash"}