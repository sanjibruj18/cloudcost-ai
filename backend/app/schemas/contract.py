"""The API contract: request and response models for every endpoint.

Version 0.1. Changes after agreement must be ADDITIVE (new optional fields) so the
frontend does not break. Each response model carries an example; the tests check
that every example is valid, and scripts/export_openapi.py turns them into mock
JSON files for frontend development. Example numbers are illustrative only.
"""
from datetime import date, datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------- shared ----
class ReviewStatus(str, Enum):
    pending = "pending"
    accepted = "accepted"
    rejected = "rejected"
    deferred = "deferred"


class ReviewDecision(str, Enum):
    accepted = "accepted"
    rejected = "rejected"
    deferred = "deferred"


class Horizon(int, Enum):
    """Forecast horizon in days."""
    one_day = 1
    seven_days = 7
    thirty_days = 30


ModelName = Literal["seasonal_naive", "linear_regression", "arima", "lstm"]
AnomalyMethod = Literal["rolling_mean_3sd", "median_mad"]
RecommendationCategory = Literal[
    "idle_resource", "downsize", "autoscaling",
    "schedule_shutdown", "unattached_storage", "cost_anomaly",
]


class DateRange(BaseModel):
    start: date
    end: date


class ErrorResponse(BaseModel):
    detail: str
    model_config = ConfigDict(json_schema_extra={"examples": [
        {"detail": "Dataset not found."}
    ]})


class ValidationErrorResponse(BaseModel):
    """Returned with HTTP 422 when an uploaded file is rejected."""
    detail: str
    errors: list[str]
    warnings: list[str] = []
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "detail": "The file failed validation.",
        "errors": ["Missing required column(s): cost_usd."],
        "warnings": [],
    }]})


# --------------------------------------------------------------- datasets ----
class DatasetUploadResponse(BaseModel):
    dataset_id: str
    filename: str
    row_count: int
    n_days: int
    date_min: date
    date_max: date
    services: list[str]
    dataset_type: str = Field(description="Value of the dataset_type column, e.g. synthetic_simulation.")
    warnings: list[str] = []
    validation_status: Literal["valid"] = "valid"
    model_config = ConfigDict(json_schema_extra={"examples": [{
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
    }]})


# ------------------------------------------------------------------- cost ----
class ServiceCost(BaseModel):
    service: str
    total_cost_usd: float
    share_pct: float


class DailyCost(BaseModel):
    date: date
    cost_usd: float


class AvailableFilters(BaseModel):
    """Values the user can pick in the Cost explorer filters."""
    services: list[str]
    regions: list[str]
    environments: list[str]


class CostSummaryResponse(BaseModel):
    dataset_id: str
    dataset_type: str
    currency: Literal["USD"] = "USD"
    start_date: date
    end_date: date
    n_days: int = Field(description="Calendar days in the period. Days with no matching rows count as cost 0.")
    total_cost_usd: float
    daily_average_usd: float = Field(description="total_cost_usd divided by n_days.")
    service_breakdown: list[ServiceCost]
    daily_costs: list[DailyCost] = Field(description="One entry per calendar day, 0.0 where nothing matched.")
    available_filters: Optional[AvailableFilters] = Field(
        default=None, description="Values for the filter dropdowns.")
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "dataset_id": "ds_0001",
        "dataset_type": "synthetic_simulation",
        "currency": "USD",
        "start_date": "2024-01-01",
        "end_date": "2025-12-30",
        "n_days": 730,
        "total_cost_usd": 92064.02,
        "daily_average_usd": 126.12,
        "service_breakdown": [
            {"service": "Compute", "total_cost_usd": 45218.77, "share_pct": 49.12},
            {"service": "Storage", "total_cost_usd": 21359.84, "share_pct": 23.2},
        ],
        "daily_costs": [
            {"date": "2024-01-01", "cost_usd": 119.45},
            {"date": "2024-01-02", "cost_usd": 112.3},
        ],
        "available_filters": {
            "services": ["Compute", "Database", "Networking", "Storage"],
            "regions": ["eu-west-1", "us-east-1", "us-west-2"],
            "environments": ["development", "production", "staging"],
        },
    }]})


# --------------------------------------------------------------- forecast ----
class Metrics(BaseModel):
    mae: float
    rmse: float
    mape: float
    wape: Optional[float] = Field(default=None, description="Only when the data has zero-cost days.")


class ModelMetrics(Metrics):
    model_name: ModelName


class ForecastPoint(BaseModel):
    date: date
    actual: Optional[float] = Field(default=None, description="null for future days.")
    predicted: float


class ForecastResponse(BaseModel):
    dataset_id: str
    model_name: ModelName
    horizon_days: int
    train_period: DateRange
    test_period: DateRange
    metrics: Metrics
    points: list[ForecastPoint]
    comparison: list[ModelMetrics] = Field(description="Metrics of every model on the same test set.")
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "dataset_id": "ds_0001",
        "model_name": "linear_regression",
        "horizon_days": 1,
        "train_period": {"start": "2024-01-08", "end": "2025-08-07"},
        "test_period": {"start": "2025-08-08", "end": "2025-12-30"},
        "metrics": {"mae": 5.5, "rmse": 8.2, "mape": 4.1, "wape": None},
        "points": [
            {"date": "2025-08-08", "actual": 131.2, "predicted": 129.8},
            {"date": "2025-08-09", "actual": 112.4, "predicted": 114.0},
        ],
        "comparison": [
            {"model_name": "seasonal_naive", "mae": 7.0, "rmse": 10.9, "mape": 5.5, "wape": None},
            {"model_name": "linear_regression", "mae": 5.5, "rmse": 8.2, "mape": 4.1, "wape": None},
        ],
    }]})


# -------------------------------------------------------------- anomalies ----
class AnomalyPoint(BaseModel):
    date: date
    cost_usd: float
    threshold_usd: Optional[float] = Field(default=None, description="null while history is too short.")
    is_flagged: bool


class AnomalyEvent(BaseModel):
    event_id: str
    date: date
    service: Optional[str] = Field(default=None, description="null means the daily total.")
    observed_cost_usd: float
    threshold_usd: float
    review_status: ReviewStatus = ReviewStatus.pending


class AnomalyEvaluation(BaseModel):
    precision: float
    recall: float
    true_positives: int
    false_alerts: int
    labelled_anomalies: int


class AnomalyResponse(BaseModel):
    dataset_id: str
    method: AnomalyMethod
    service: Optional[str] = None
    rule_description: str
    series: list[AnomalyPoint]
    events: list[AnomalyEvent]
    evaluation: Optional[AnomalyEvaluation] = Field(
        default=None, description="Only when the data has is_injected_anomaly labels.")
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "dataset_id": "ds_0001",
        "method": "rolling_mean_3sd",
        "service": "Compute",
        "rule_description": "Flag a day above the previous 28-day mean plus 3 standard deviations (at least 14 days of history).",
        "series": [
            {"date": "2025-11-21", "cost_usd": 70.1, "threshold_usd": 82.4, "is_flagged": False},
            {"date": "2025-11-22", "cost_usd": 154.36, "threshold_usd": 82.9, "is_flagged": True},
        ],
        "events": [{
            "event_id": "an_0001", "date": "2025-11-22", "service": "Compute",
            "observed_cost_usd": 154.36, "threshold_usd": 82.9, "review_status": "pending",
        }],
        "evaluation": None,
    }]})


# --------------------------------------------------------- recommendations ----
class Recommendation(BaseModel):
    recommendation_id: str
    category: RecommendationCategory
    service: str
    resource_id: Optional[str] = None
    title: str
    evidence: list[str]
    suggested_action: str
    estimated_monthly_saving_usd: Optional[float] = Field(
        default=None, description="An ESTIMATE, never a verified saving.")
    saving_is_estimate: bool = True
    safety_note: str = "Advisory only. The platform never changes cloud resources."
    status: ReviewStatus = ReviewStatus.pending


class RecommendationsResponse(BaseModel):
    total: int
    items: list[Recommendation]
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "total": 1,
        "items": [{
            "recommendation_id": "rec_0001",
            "category": "idle_resource",
            "service": "Compute",
            "resource_id": "res-0007",
            "title": "Review idle virtual machine",
            "evidence": ["Peak CPU 3.8% over 14 days", "Running 168 hours per week"],
            "suggested_action": "Check whether the instance is still needed; consider removal after review.",
            "estimated_monthly_saving_usd": 60.0,
            "saving_is_estimate": True,
            "safety_note": "Advisory only. The platform never changes cloud resources.",
            "status": "pending",
        }],
    }]})


class ReviewRequest(BaseModel):
    reviewer: str = Field(min_length=1, max_length=100)
    decision: ReviewDecision
    notes: Optional[str] = Field(default=None, max_length=1000)
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "reviewer": "Shankadeep Dey",
        "decision": "accepted",
        "notes": "Confirmed with the project owner.",
    }]})


class ReviewResponse(BaseModel):
    recommendation_id: str
    status: ReviewStatus
    reviewer: str
    decision: ReviewDecision
    notes: Optional[str] = None
    reviewed_at: datetime
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "recommendation_id": "rec_0001",
        "status": "accepted",
        "reviewer": "Shankadeep Dey",
        "decision": "accepted",
        "notes": "Confirmed with the project owner.",
        "reviewed_at": "2026-01-10T10:30:00Z",
    }]})


# Response/request models that carry examples (used by tests and the export script).
EXAMPLE_MODELS = {
    "dataset_upload": DatasetUploadResponse,
    "cost_summary": CostSummaryResponse,
    "forecast": ForecastResponse,
    "anomalies": AnomalyResponse,
    "recommendations": RecommendationsResponse,
    "review_request": ReviewRequest,
    "review_response": ReviewResponse,
    "error": ErrorResponse,
    "validation_error": ValidationErrorResponse,
}


def first_example(model: type[BaseModel]) -> dict:
    """Return the first example stored on a contract model."""
    return model.model_config["json_schema_extra"]["examples"][0]