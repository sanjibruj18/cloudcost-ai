"""Checks the MongoDB connection and the storage code against the real database.

It connects, creates the indexes, saves the 90-day sample dataset under the
temporary id "ds_dbcheck", reads it back, compares, then deletes it again.
Your connection string is never printed.

Run from the project root:
    python scripts/check_db.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pymongo.errors import ConfigurationError, OperationFailure, ServerSelectionTimeoutError  # noqa: E402

from backend.app.core.config import get_settings  # noqa: E402
from backend.app.db.mongo import (  # noqa: E402
    BILLING_RECORDS,
    DATASETS,
    DatabaseNotConfigured,
    create_client,
    ensure_indexes,
    get_database,
    ping,
)
from backend.app.db.repository import (  # noqa: E402
    delete_dataset,
    get_dataset,
    load_billing_df,
    save_dataset,
)
from data_generator.config import BILLING_SAMPLE_FILENAME, SAMPLE_DIR  # noqa: E402
from ml.preprocessing.validation import load_billing  # noqa: E402

CHECK_ID = "ds_dbcheck"


def main() -> int:
    settings = get_settings()
    try:
        client = create_client(settings)
    except DatabaseNotConfigured as exc:
        print(f"NOT CONFIGURED: {exc}")
        return 1

    print("1. Connecting to MongoDB ...")
    try:
        ping(client)
        version = client.server_info().get("version", "unknown")
    except ServerSelectionTimeoutError:
        print("   FAILED: could not reach the server.")
        print("   Check: (a) internet connection, (b) your current IP is allowed in Atlas")
        print("   'Network Access', (c) the cluster is not paused, (d) MONGODB_URI is correct.")
        return 1
    except OperationFailure as exc:
        print(f"   FAILED: the server rejected the login ({exc.code}).")
        print("   Check the database username and password. Special characters in the")
        print("   password must be URL-encoded (or use an auto-generated password).")
        return 1
    except ConfigurationError as exc:
        print(f"   FAILED: the connection string looks wrong or DNS failed: {exc}")
        return 1
    print(f"   OK. Server version {version}. Database name: {settings.mongodb_db_name}")

    db = get_database(client, settings)

    print("2. Creating indexes ...")
    ensure_indexes(db)
    print("   OK")

    print("3. Saving and reading back the sample dataset ...")
    billing, report = load_billing(SAMPLE_DIR / BILLING_SAMPLE_FILENAME)
    delete_dataset(db, CHECK_ID)  # clean up after any earlier failed run
    try:
        meta = save_dataset(db, "check_db_sample.csv", billing, report, dataset_id=CHECK_ID)
        stored = get_dataset(db, CHECK_ID)
        loaded = load_billing_df(db, CHECK_ID)
        rows_ok = len(loaded) == len(billing) == meta["row_count"]
        sums_ok = abs(loaded["cost_usd"].sum() - billing["cost_usd"].sum()) < 1e-6
        dates_ok = (loaded["date"].min() == billing["date"].min()
                    and loaded["date"].max() == billing["date"].max())
        print(f"   saved {meta['row_count']} rows, {stored['n_days']} days, "
              f"{stored['date_min']} to {stored['date_max']}")
        print(f"   rows match: {rows_ok} | cost total matches: {sums_ok} | dates match: {dates_ok}")
        passed = rows_ok and sums_ok and dates_ok
    finally:
        delete_dataset(db, CHECK_ID)

    print("4. Cleaning up ...")
    left = db[BILLING_RECORDS].count_documents({"dataset_id": CHECK_ID}) \
        + db[DATASETS].count_documents({"dataset_id": CHECK_ID})
    print(f"   leftover check documents: {left}")

    ok = passed and left == 0
    print("\nDATABASE CHECK PASSED." if ok else "\nDATABASE CHECK FAILED.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())