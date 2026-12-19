"""Tests for POST /datasets/upload and GET /cost/summary (in-memory fake database)."""
import io

import mongomock
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.app.api.deps import get_db
from backend.app.core.config import Settings
from backend.app.db.mongo import BILLING_RECORDS, DATASETS
from backend.app.main import create_app
from data_generator.generate_billing import generate_billing
from ml.preprocessing.validation import clean_billing

RAW = generate_billing()
BILLING = clean_billing(RAW)
FULL_CSV = RAW.to_csv(index=False).encode()
SMALL_RAW = RAW[RAW["date"] <= "2024-04-09"]             # 100 days
SMALL_CSV = SMALL_RAW.to_csv(index=False).encode()


def make_client(db=None, **settings):
    """App wired to a fake in-memory database (no unique index, so it is fast)."""
    db = db if db is not None else mongomock.MongoClient()["cloudcost_api_test"]
    app = create_app(Settings(_env_file=None, **settings))
    app.dependency_overrides[get_db] = lambda: db
    return TestClient(app), db


def upload(client, content, name="billing.csv"):
    return client.post("/datasets/upload", files={"file": (name, io.BytesIO(content), "text/csv")})


# ------------------------------------------------------------------ upload ----
def test_upload_valid_file():
    client, db = make_client()
    response = upload(client, FULL_CSV, "synthetic_cloud_billing_dataset.csv")
    assert response.status_code == 200
    body = response.json()
    assert body == {
        "dataset_id": "ds_0001",
        "filename": "synthetic_cloud_billing_dataset.csv",
        "row_count": 2920,
        "n_days": 730,
        "date_min": "2024-01-01",
        "date_max": "2025-12-30",
        "services": ["Compute", "Database", "Networking", "Storage"],
        "dataset_type": "synthetic_simulation",
        "warnings": [],
        "validation_status": "valid",
    }
    assert db[DATASETS].count_documents({}) == 1
    assert db[BILLING_RECORDS].count_documents({}) == 2920


def test_second_upload_gets_the_next_id():
    client, db = make_client()
    assert upload(client, SMALL_CSV).json()["dataset_id"] == "ds_0001"
    assert upload(client, SMALL_CSV).json()["dataset_id"] == "ds_0002"
    assert db[DATASETS].count_documents({}) == 2


def test_upload_without_anomaly_labels_is_accepted():
    client, _ = make_client()
    minimal = SMALL_RAW.drop(columns=["dataset_type", "is_injected_anomaly"]).to_csv(index=False).encode()
    response = upload(client, minimal)
    assert response.status_code == 200
    assert response.json()["dataset_type"] == "unknown"


def test_upload_reports_warnings_but_accepts():
    client, _ = make_client()
    data = SMALL_RAW.copy()
    data.loc[data.index[0], "cost_usd"] = 0.0
    response = upload(client, data.to_csv(index=False).encode())
    assert response.status_code == 200
    assert any("WAPE" in w for w in response.json()["warnings"])


@pytest.mark.parametrize("name", ["billing.txt", "billing.xlsx", "billing", "billing.csv.exe"])
def test_upload_rejects_non_csv_names(name):
    client, db = make_client()
    response = upload(client, SMALL_CSV, name)
    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "The file failed validation."
    assert any(".csv" in e for e in body["errors"])
    assert db[DATASETS].count_documents({}) == 0


def test_upload_rejects_a_file_with_a_missing_column():
    client, db = make_client()
    broken = SMALL_RAW.drop(columns=["cost_usd"]).to_csv(index=False).encode()
    response = upload(client, broken)
    assert response.status_code == 422
    body = response.json()
    assert body["detail"] == "The file failed validation."
    assert any("cost_usd" in e for e in body["errors"])
    assert body["warnings"] == []
    assert db[DATASETS].count_documents({}) == 0 and db[BILLING_RECORDS].count_documents({}) == 0


def test_upload_rejects_missing_days():
    client, _ = make_client()
    gapped = SMALL_RAW[SMALL_RAW["date"] != "2024-02-03"].to_csv(index=False).encode()
    response = upload(client, gapped)
    assert response.status_code == 422
    assert any("2024-02-03" in e for e in response.json()["errors"])


@pytest.mark.parametrize("content", [b"", b"\x00\x01\x02\xff\xfe binary \x80", b"just some text"])
def test_upload_rejects_unreadable_or_garbage_files(content):
    client, db = make_client()
    response = upload(client, content)
    assert response.status_code == 422
    assert response.json()["errors"]
    assert db[DATASETS].count_documents({}) == 0


def test_upload_rejects_files_over_the_size_limit():
    client, db = make_client(max_upload_mb=1)
    response = upload(client, b"x" * (1024 * 1024 + 1), "big.csv")
    assert response.status_code == 413
    assert "1 MB" in response.json()["detail"]
    assert db[DATASETS].count_documents({}) == 0


@pytest.mark.parametrize("sent, stored", [
    ("..\\..\\secret\\evil.csv", "evil.csv"),
    ("../../etc/evil.csv", "evil.csv"),
    ("C:\\fakepath\\billing.csv", "billing.csv"),
])
def test_only_the_base_file_name_is_kept(sent, stored):
    client, _ = make_client()
    assert upload(client, SMALL_CSV, sent).json()["filename"] == stored


# ------------------------------------------------------ database availability ----
def test_database_not_configured_returns_503():
    client = TestClient(create_app(Settings(_env_file=None)))
    response = upload(client, SMALL_CSV)
    assert response.status_code == 503
    assert "MONGODB_URI" in response.json()["detail"]
    assert client.get("/cost/summary").status_code == 503


def test_unreachable_database_returns_503():
    settings = Settings(mongodb_uri="mongodb://127.0.0.1:1", mongodb_timeout_ms=300, _env_file=None)
    client = TestClient(create_app(settings))
    response = client.get("/cost/summary")
    assert response.status_code == 503
    assert "database is unavailable" in response.json()["detail"]


# ------------------------------------------------------------ cost summary ----
@pytest.fixture(scope="module")
def cost_client():
    client, _ = make_client()
    assert upload(client, FULL_CSV, "full.csv").status_code == 200
    return client


def test_cost_summary_without_any_dataset_is_404():
    client, _ = make_client()
    response = client.get("/cost/summary")
    assert response.status_code == 404
    assert "No dataset" in response.json()["detail"]


def test_cost_summary_unknown_dataset_is_404(cost_client):
    response = cost_client.get("/cost/summary?dataset_id=ds_9999")
    assert response.status_code == 404
    assert "ds_9999" in response.json()["detail"]


def test_cost_summary_full_period(cost_client):
    body = cost_client.get("/cost/summary").json()
    assert body["dataset_id"] == "ds_0001"
    assert body["dataset_type"] == "synthetic_simulation"
    assert body["currency"] == "USD"
    assert body["start_date"] == "2024-01-01" and body["end_date"] == "2025-12-30"
    assert body["n_days"] == 730
    assert body["total_cost_usd"] == pytest.approx(BILLING["cost_usd"].sum(), abs=0.01)
    assert body["daily_average_usd"] == pytest.approx(BILLING["cost_usd"].sum() / 730, abs=0.01)
    assert len(body["daily_costs"]) == 730
    assert body["daily_costs"][0]["date"] == "2024-01-01"
    assert body["daily_costs"][-1]["date"] == "2025-12-30"
    assert sum(d["cost_usd"] for d in body["daily_costs"]) == pytest.approx(body["total_cost_usd"], abs=1.0)


def test_cost_summary_service_breakdown(cost_client):
    body = cost_client.get("/cost/summary").json()
    breakdown = body["service_breakdown"]
    assert [s["service"] for s in breakdown] == ["Compute", "Storage", "Database", "Networking"]
    expected = BILLING.groupby("service")["cost_usd"].sum()
    for item in breakdown:
        assert item["total_cost_usd"] == pytest.approx(expected[item["service"]], abs=0.01)
    assert sum(s["share_pct"] for s in breakdown) == pytest.approx(100.0, abs=0.05)
    assert breakdown[0]["share_pct"] == pytest.approx(49.12, abs=0.01)


def test_cost_summary_available_filters(cost_client):
    filters = cost_client.get("/cost/summary").json()["available_filters"]
    assert filters["services"] == ["Compute", "Database", "Networking", "Storage"]
    assert filters["regions"] == ["eu-west-1", "us-east-1", "us-west-2"]
    assert filters["environments"] == ["development", "production", "staging"]


def test_cost_summary_date_range(cost_client):
    body = cost_client.get("/cost/summary?start_date=2024-02-01&end_date=2024-02-29").json()
    assert body["n_days"] == 29 and len(body["daily_costs"]) == 29
    feb = BILLING[(BILLING["date"] >= "2024-02-01") & (BILLING["date"] <= "2024-02-29")]
    assert body["total_cost_usd"] == pytest.approx(feb["cost_usd"].sum(), abs=0.01)
    assert body["daily_average_usd"] == pytest.approx(feb["cost_usd"].sum() / 29, abs=0.01)


def test_cost_summary_clamps_the_period_to_the_dataset(cost_client):
    body = cost_client.get("/cost/summary?start_date=2023-12-01&end_date=2024-01-10").json()
    assert body["start_date"] == "2024-01-01" and body["end_date"] == "2024-01-10"
    assert body["n_days"] == 10


def test_cost_summary_service_filter(cost_client):
    body = cost_client.get("/cost/summary?service=Compute").json()
    expected = BILLING[BILLING["service"] == "Compute"]["cost_usd"].sum()
    assert body["total_cost_usd"] == pytest.approx(expected, abs=0.01)
    assert [s["service"] for s in body["service_breakdown"]] == ["Compute"]
    assert body["service_breakdown"][0]["share_pct"] == 100.0
    assert body["n_days"] == 730


def test_cost_summary_region_and_environment_filters(cost_client):
    body = cost_client.get("/cost/summary?region=us-east-1&environment=production").json()
    rows = BILLING[(BILLING["region"] == "us-east-1") & (BILLING["environment"] == "production")]
    assert body["total_cost_usd"] == pytest.approx(rows["cost_usd"].sum(), abs=0.01)
    zero_days = 730 - rows["date"].nunique()
    assert len(body["daily_costs"]) == 730                       # one entry per calendar day
    assert sum(1 for d in body["daily_costs"] if d["cost_usd"] == 0.0) == zero_days
    assert zero_days > 0                                         # this filter really leaves gaps


def test_cost_summary_filter_with_no_matching_rows_in_the_period(cost_client):
    # one day, one service/region/environment combination that is unlikely to exist on that day
    body = cost_client.get(
        "/cost/summary?start_date=2024-01-01&end_date=2024-01-01&service=Networking&region=eu-west-1&environment=staging"
    ).json()
    rows = BILLING[(BILLING["date"] == "2024-01-01") & (BILLING["service"] == "Networking")
                   & (BILLING["region"] == "eu-west-1") & (BILLING["environment"] == "staging")]
    assert body["total_cost_usd"] == pytest.approx(rows["cost_usd"].sum(), abs=0.01)
    assert body["n_days"] == 1
    if rows.empty:
        assert body["service_breakdown"] == [] and body["daily_average_usd"] == 0.0


@pytest.mark.parametrize("query, fragment", [
    ("service=Quantum", "Unknown service 'Quantum'"),
    ("region=mars-1", "Unknown region"),
    ("environment=qa", "Unknown environment"),
    ("start_date=2025-02-01&end_date=2025-01-01", "must not be after"),
    ("start_date=2030-01-01", "outside the dataset's date range"),
    ("end_date=2020-01-01", "outside the dataset's date range"),
])
def test_cost_summary_rejects_invalid_requests(cost_client, query, fragment):
    response = cost_client.get(f"/cost/summary?{query}")
    assert response.status_code == 422
    assert fragment in response.json()["detail"]


def test_cost_summary_can_select_a_dataset_by_id():
    client, _ = make_client()
    upload(client, SMALL_CSV)                      # ds_0001: 100 days
    upload(client, FULL_CSV)                       # ds_0002: 730 days (the latest)
    assert client.get("/cost/summary").json()["dataset_id"] == "ds_0002"
    assert client.get("/cost/summary").json()["n_days"] == 730
    first = client.get("/cost/summary?dataset_id=ds_0001").json()
    assert first["dataset_id"] == "ds_0001" and first["n_days"] == 100
    assert first["end_date"] == "2024-04-09"


def test_uploaded_data_feeds_the_preprocessing_pipeline():
    from backend.app.db.repository import load_billing_df
    from ml.preprocessing.aggregation import daily_total
    from ml.preprocessing.features import make_features

    client, db = make_client()
    upload(client, FULL_CSV)
    features = make_features(daily_total(load_billing_df(db, "ds_0001")))
    assert len(features) == 723