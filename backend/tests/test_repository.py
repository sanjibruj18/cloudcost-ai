"""Tests for the MongoDB connection helpers and the repository (using an in-memory fake).

mongomock checks unique indexes very slowly for big inserts (real MongoDB does not),
so tests that need the unique index use a small 100-day dataset, and the full-size
2,920-row tests use a database without that index.
"""
import mongomock
import pandas as pd
import pytest
from pymongo.errors import ServerSelectionTimeoutError

from backend.app.core.config import Settings
from backend.app.db.mongo import (
    BILLING_RECORDS,
    DATASETS,
    DatabaseNotConfigured,
    create_client,
    ensure_indexes,
    ping,
)
from backend.app.db.repository import (
    DatasetNotFound,
    delete_dataset,
    get_dataset,
    get_latest_dataset,
    load_billing_df,
    next_dataset_id,
    resolve_dataset,
    save_dataset,
)
from data_generator.generate_billing import generate_billing
from ml.preprocessing.validation import clean_billing, validate_billing


@pytest.fixture(scope="module")
def raw():
    return generate_billing()


@pytest.fixture(scope="module")
def billing(raw):
    return clean_billing(raw)


@pytest.fixture(scope="module")
def report(raw):
    return validate_billing(raw)


@pytest.fixture(scope="module")
def small_raw(raw):
    return raw[raw["date"] <= "2024-04-09"]          # 100 days, 400 rows


@pytest.fixture(scope="module")
def small(small_raw):
    return clean_billing(small_raw)


@pytest.fixture(scope="module")
def small_report(small_raw):
    return validate_billing(small_raw)


@pytest.fixture()
def db():
    """Fake database WITH the unique indexes."""
    database = mongomock.MongoClient()["cloudcost_test"]
    ensure_indexes(database)
    return database


@pytest.fixture()
def plain_db():
    """Fake database WITHOUT indexes (fast for the full-size tests)."""
    return mongomock.MongoClient()["cloudcost_plain"]


# ------------------------------------------------------------ connection ----
@pytest.mark.parametrize("uri", ["", "   ", "your-atlas-connection-string-here"])
def test_missing_or_placeholder_uri_is_reported(uri):
    with pytest.raises(DatabaseNotConfigured):
        create_client(Settings(mongodb_uri=uri, _env_file=None))


def test_unreachable_server_fails_fast_with_a_clear_error():
    settings = Settings(mongodb_uri="mongodb://127.0.0.1:1", mongodb_timeout_ms=300, _env_file=None)
    client = create_client(settings)
    try:
        with pytest.raises(ServerSelectionTimeoutError):
            ping(client)
    finally:
        client.close()


def test_settings_have_a_database_timeout():
    assert Settings(_env_file=None).mongodb_timeout_ms == 5000


def test_indexes_are_created_and_unique(db):
    ensure_indexes(db)  # running twice must be harmless
    info = db[BILLING_RECORDS].index_information()
    assert info["dataset_date_service_unique"]["unique"] is True
    assert any(v.get("unique") for v in db[DATASETS].index_information().values())


# ------------------------------------------------------------------- ids ----
def test_dataset_ids_are_sequential(plain_db):
    assert [next_dataset_id(plain_db) for _ in range(3)] == ["ds_0001", "ds_0002", "ds_0003"]


# -------------------------------------------------------- save and load ----
def test_save_returns_correct_metadata(plain_db, billing, report):
    meta = save_dataset(plain_db, "billing.csv", billing, report)
    assert meta["dataset_id"] == "ds_0001"
    assert meta["filename"] == "billing.csv"
    assert meta["row_count"] == 2920
    assert meta["n_days"] == 730
    assert meta["date_min"] == "2024-01-01" and meta["date_max"] == "2025-12-30"
    assert meta["services"] == ["Compute", "Database", "Networking", "Storage"]
    assert meta["dataset_type"] == "synthetic_simulation"
    assert meta["warnings"] == []
    assert "_id" not in meta


def test_records_round_trip(plain_db, billing, report):
    meta = save_dataset(plain_db, "billing.csv", billing, report)
    assert plain_db[BILLING_RECORDS].count_documents({"dataset_id": meta["dataset_id"]}) == 2920
    loaded = load_billing_df(plain_db, meta["dataset_id"])
    assert list(loaded.columns) == list(billing.columns)
    assert len(loaded) == len(billing)
    assert pd.api.types.is_datetime64_any_dtype(loaded["date"])
    assert loaded["date"].min() == pd.Timestamp("2024-01-01")
    assert loaded["date"].max() == pd.Timestamp("2025-12-30")
    assert loaded["cost_usd"].sum() == pytest.approx(billing["cost_usd"].sum())
    assert int(loaded["is_injected_anomaly"].sum()) == 10
    expected = billing.sort_values(["date", "service"]).reset_index(drop=True)
    assert (loaded["service"] == expected["service"]).all()
    assert loaded["cost_usd"].to_numpy() == pytest.approx(expected["cost_usd"].to_numpy())


def test_loaded_data_works_with_the_preprocessing_pipeline(plain_db, billing, report):
    from ml.preprocessing.aggregation import daily_total
    from ml.preprocessing.features import make_features

    meta = save_dataset(plain_db, "billing.csv", billing, report)
    features = make_features(daily_total(load_billing_df(plain_db, meta["dataset_id"])))
    assert len(features) == 723


def test_optional_columns_are_not_required(db, small, small_report):
    minimal = small.drop(columns=["dataset_type", "is_injected_anomaly"])
    meta = save_dataset(db, "minimal.csv", minimal, small_report)
    assert meta["dataset_type"] == "unknown"
    loaded = load_billing_df(db, meta["dataset_id"])
    assert "is_injected_anomaly" not in loaded.columns and len(loaded) == 400


def test_two_datasets_are_kept_separate(db, small, small_report):
    first = save_dataset(db, "a.csv", small, small_report)
    second = save_dataset(db, "b.csv", small.head(200), small_report)
    assert len(load_billing_df(db, first["dataset_id"])) == 400
    assert len(load_billing_df(db, second["dataset_id"])) == 200


# ---------------------------------------------------------------- lookup ----
def test_get_and_resolve_dataset(db, small, small_report):
    first = save_dataset(db, "a.csv", small, small_report)
    second = save_dataset(db, "b.csv", small, small_report)
    assert get_dataset(db, first["dataset_id"])["filename"] == "a.csv"
    assert get_latest_dataset(db)["dataset_id"] == second["dataset_id"]
    assert resolve_dataset(db)["dataset_id"] == second["dataset_id"]
    assert resolve_dataset(db, first["dataset_id"])["dataset_id"] == first["dataset_id"]


def test_missing_datasets_raise_not_found(db):
    with pytest.raises(DatasetNotFound):
        get_dataset(db, "ds_9999")
    with pytest.raises(DatasetNotFound, match="No dataset"):
        get_latest_dataset(db)
    with pytest.raises(DatasetNotFound):
        load_billing_df(db, "ds_9999")


# ---------------------------------------------------------------- delete ----
def test_delete_removes_metadata_and_records(db, small, small_report):
    meta = save_dataset(db, "a.csv", small, small_report)
    assert delete_dataset(db, meta["dataset_id"]) is True
    assert db[DATASETS].count_documents({}) == 0
    assert db[BILLING_RECORDS].count_documents({}) == 0
    assert delete_dataset(db, meta["dataset_id"]) is False


def test_failed_save_is_rolled_back(db, small, small_report):
    # A record with the same (dataset, date, service) already exists, so the insert must fail.
    db[BILLING_RECORDS].insert_one(
        {"dataset_id": "ds_dup", "date": pd.Timestamp("2024-01-01").to_pydatetime(), "service": "Compute"}
    )
    with pytest.raises(Exception):
        save_dataset(db, "dup.csv", small, small_report, dataset_id="ds_dup")
    assert db[DATASETS].count_documents({"dataset_id": "ds_dup"}) == 0
    assert db[BILLING_RECORDS].count_documents({"dataset_id": "ds_dup"}) == 0