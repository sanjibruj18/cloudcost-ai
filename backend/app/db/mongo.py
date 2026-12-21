"""MongoDB connection helpers (Atlas or a local server)."""
import certifi
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

DATASETS = "datasets"
BILLING_RECORDS = "billing_records"
COUNTERS = "counters"
COMPANIES = "companies"
USERS = "users"


class DatabaseNotConfigured(RuntimeError):
    """MONGODB_URI is missing or still the placeholder from .env.example."""


def create_client(settings) -> MongoClient:
    """Build a client. pymongo connects lazily, so call ping() to test the connection."""
    uri = (settings.mongodb_uri or "").strip()
    if not uri or uri.startswith("your-atlas"):
        raise DatabaseNotConfigured(
            "MONGODB_URI is not set. Create a .env file (see .env.example) and add your "
            "Atlas connection string."
        )
    options = {"serverSelectionTimeoutMS": settings.mongodb_timeout_ms, "appName": "cloudcost"}
    if uri.startswith("mongodb+srv://"):
        options["tlsCAFile"] = certifi.where()  # avoids certificate problems on some PCs
    return MongoClient(uri, **options)


def get_database(client: MongoClient, settings) -> Database:
    return client[settings.mongodb_db_name]


def ping(client: MongoClient) -> None:
    """Raises an exception if the server cannot be reached or the login is wrong."""
    client.admin.command("ping")


def ensure_indexes(db: Database) -> None:
    """Create the indexes the application relies on. Safe to run many times."""
    db[DATASETS].create_index([("dataset_id", ASCENDING)], unique=True)
    db[DATASETS].create_index([("uploaded_at", DESCENDING)])
    db[BILLING_RECORDS].create_index(
        [("dataset_id", ASCENDING), ("date", ASCENDING), ("service", ASCENDING)],
        unique=True,
        name="dataset_date_service_unique",
    )
    db[COMPANIES].create_index([("company_id", ASCENDING)], unique=True)
    db[USERS].create_index([("email", ASCENDING)], unique=True, name="email_unique")
    db[USERS].create_index([("company_id", ASCENDING)])