"""Tests for the FastAPI skeleton and the API contract."""
import io

import pytest
from fastapi.testclient import TestClient

from backend.app.core.config import Settings
from backend.app.main import create_app
from backend.app.schemas.contract import EXAMPLE_MODELS, first_example

EXPECTED_PATHS = {
    "/health",
    "/datasets/upload",
    "/cost/summary",
    "/forecast",
    "/anomalies",
    "/recommendations",
    "/recommendations/{recommendation_id}/review",
}


@pytest.fixture(scope="module")
def client():
    return TestClient(create_app(Settings(_env_file=None)))


# ------------------------------------------------------------------ basics ----
def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "app": "CloudCost API",
        "version": "0.1.0",
        "environment": "development",
    }


def test_docs_and_openapi_are_served(client):
    assert client.get("/docs").status_code == 200
    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    assert set(schema.json()["paths"]) == EXPECTED_PATHS


# ------------------------------------------------------- contract endpoints ----
@pytest.mark.parametrize("method, url", [
    ("get", "/cost/summary"),
    ("get", "/cost/summary?start_date=2024-01-01&end_date=2024-02-01&service=Compute"),
    ("get", "/forecast"),
    ("get", "/forecast?model=arima&horizon=7"),
    ("get", "/anomalies?method=median_mad&service=Storage"),
    ("get", "/recommendations"),
    ("get", "/recommendations?status=pending"),
])
def test_unbuilt_get_endpoints_return_501(client, method, url):
    response = getattr(client, method)(url)
    assert response.status_code == 501
    assert "Not implemented yet" in response.json()["detail"]


def test_upload_accepts_a_file_then_returns_501(client):
    files = {"file": ("billing.csv", io.BytesIO(b"date,service\n"), "text/csv")}
    response = client.post("/datasets/upload", files=files)
    assert response.status_code == 501


def test_upload_without_a_file_is_a_validation_error(client):
    assert client.post("/datasets/upload").status_code == 422


def test_review_with_valid_body_returns_501(client):
    body = first_example(EXAMPLE_MODELS["review_request"])
    response = client.post("/recommendations/rec_0001/review", json=body)
    assert response.status_code == 501


# --------------------------------------------------- request validation works ----
@pytest.mark.parametrize("url", [
    "/forecast?horizon=5",
    "/forecast?horizon=abc",
    "/forecast?model=prophet",
    "/anomalies?method=magic",
    "/recommendations?status=done",
    "/cost/summary?start_date=not-a-date",
])
def test_invalid_query_values_are_rejected_with_422(client, url):
    assert client.get(url).status_code == 422


@pytest.mark.parametrize("body", [
    {"reviewer": "A", "decision": "maybe"},
    {"reviewer": "A", "decision": "pending"},
    {"reviewer": "", "decision": "accepted"},
    {"decision": "accepted"},
    {"reviewer": "A", "decision": "accepted", "notes": "x" * 1001},
])
def test_invalid_review_bodies_are_rejected_with_422(client, body):
    assert client.post("/recommendations/rec_0001/review", json=body).status_code == 422


def test_valid_horizons_are_accepted(client):
    for horizon in (1, 7, 30):
        assert client.get(f"/forecast?horizon={horizon}").status_code == 501


# ------------------------------------------------------------ contract examples ----
@pytest.mark.parametrize("name", sorted(EXAMPLE_MODELS))
def test_contract_examples_are_valid(name):
    model = EXAMPLE_MODELS[name]
    parsed = model.model_validate(first_example(model))
    assert parsed is not None


# --------------------------------------------------------------------- CORS ----
def test_cors_allows_the_react_dev_server(client):
    response = client.get("/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_blocks_other_origins(client):
    response = client.get("/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in response.headers


# ----------------------------------------------------------------- settings ----
def test_settings_defaults():
    s = Settings(_env_file=None)
    assert s.max_upload_mb == 10
    assert s.max_upload_bytes == 10 * 1024 * 1024
    assert s.mongodb_db_name == "cloudcost"
    assert s.cors_origin_list == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_settings_read_environment_variables(monkeypatch):
    monkeypatch.setenv("MAX_UPLOAD_MB", "5")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("CORS_ORIGINS", "http://a.example, http://b.example")
    s = Settings(_env_file=None)
    assert s.max_upload_mb == 5
    assert s.app_env == "test"
    assert s.cors_origin_list == ["http://a.example", "http://b.example"]