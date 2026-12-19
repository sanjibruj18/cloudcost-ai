"""The contract endpoints.

Built so far: POST /datasets/upload and GET /cost/summary. The others are defined and
validated but return HTTP 501 until the step that implements them. Replace one handler
at a time; keep the signature and response_model so the contract does not change.
"""
import io
import re
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import JSONResponse
from pymongo.database import Database

from backend.app.api.deps import get_db
from backend.app.db.repository import DatasetNotFound, load_billing_df, resolve_dataset, save_dataset
from backend.app.schemas.contract import (
    AnomalyMethod,
    AnomalyResponse,
    CostSummaryResponse,
    DatasetUploadResponse,
    ErrorResponse,
    ForecastResponse,
    Horizon,
    ModelName,
    RecommendationsResponse,
    ReviewRequest,
    ReviewResponse,
    ReviewStatus,
    ValidationErrorResponse,
)
from backend.app.services.cost import InvalidRequest, build_cost_summary
from ml.preprocessing.validation import BillingValidationError, load_billing

router = APIRouter()

DATASET_ID_HELP = "Dataset to use. If omitted, the most recently uploaded dataset is used."
NOT_FOUND = {404: {"model": ErrorResponse, "description": "Dataset not found."}}
NOT_BUILT = {501: {"model": ErrorResponse, "description": "Not implemented yet."}}
UNAVAILABLE = {503: {"model": ErrorResponse, "description": "Database not configured or unreachable."}}


def not_implemented(step: str):
    raise HTTPException(status_code=501, detail=f"Not implemented yet. Planned for {step}.")


def _safe_filename(name: Optional[str]) -> str:
    """Keep only the file name (no folders) and limit its length. Used for display only."""
    base = re.split(r"[\\/]", name or "upload.csv")[-1].strip()
    return (base or "upload.csv")[:200]


# ---------------------------------------------------------------- datasets ----
@router.post(
    "/datasets/upload",
    response_model=DatasetUploadResponse,
    tags=["Datasets"],
    summary="Validate and register a billing CSV",
    responses={422: {"model": ValidationErrorResponse, "description": "The file failed validation."},
               413: {"model": ErrorResponse, "description": "File larger than MAX_UPLOAD_MB."},
               **UNAVAILABLE},
)
def upload_dataset(
    request: Request,
    file: UploadFile = File(..., description="Billing CSV (see docs/data_schema.md)."),
    db: Database = Depends(get_db),
):
    settings = request.app.state.settings
    filename = _safe_filename(file.filename)

    if not filename.lower().endswith(".csv"):
        return JSONResponse(status_code=422, content={
            "detail": "The file failed validation.",
            "errors": ["Only .csv files are accepted."],
            "warnings": [],
        })

    content = file.file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail=f"File is larger than {settings.max_upload_mb} MB.")

    try:
        billing, report = load_billing(io.BytesIO(content))
    except BillingValidationError as exc:
        return JSONResponse(status_code=422, content={
            "detail": "The file failed validation.",
            "errors": exc.report.errors,
            "warnings": exc.report.warnings,
        })

    metadata = save_dataset(db, filename, billing, report)
    return DatasetUploadResponse(
        dataset_id=metadata["dataset_id"],
        filename=metadata["filename"],
        row_count=metadata["row_count"],
        n_days=metadata["n_days"],
        date_min=metadata["date_min"],
        date_max=metadata["date_max"],
        services=metadata["services"],
        dataset_type=metadata["dataset_type"],
        warnings=metadata["warnings"],
    )


# -------------------------------------------------------------------- cost ----
@router.get(
    "/cost/summary",
    response_model=CostSummaryResponse,
    tags=["Cost"],
    summary="Totals, daily average, service breakdown and daily series",
    responses={**NOT_FOUND,
               422: {"model": ErrorResponse, "description": "Invalid period or filter value."},
               **UNAVAILABLE},
)
def cost_summary(
    dataset_id: Optional[str] = Query(None, description=DATASET_ID_HELP),
    start_date: Optional[date] = Query(None, description="Inclusive, YYYY-MM-DD."),
    end_date: Optional[date] = Query(None, description="Inclusive, YYYY-MM-DD."),
    service: Optional[str] = None,
    region: Optional[str] = None,
    environment: Optional[str] = None,
    db: Database = Depends(get_db),
):
    try:
        dataset = resolve_dataset(db, dataset_id)
        df = load_billing_df(db, dataset["dataset_id"])
    except DatasetNotFound as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    try:
        return build_cost_summary(df, dataset, start_date, end_date, service, region, environment)
    except InvalidRequest as exc:
        raise HTTPException(status_code=422, detail=str(exc))


# ---------------------------------------------------------------- not built ----
@router.get(
    "/forecast",
    response_model=ForecastResponse,
    tags=["Forecast"],
    summary="Actual vs predicted cost, metrics and model comparison",
    responses={**NOT_FOUND, **NOT_BUILT},
)
def forecast(
    dataset_id: Optional[str] = Query(None, description=DATASET_ID_HELP),
    model: ModelName = "linear_regression",
    horizon: Horizon = Horizon.one_day,
):
    not_implemented("Steps 6 and 7")


@router.get(
    "/anomalies",
    response_model=AnomalyResponse,
    tags=["Anomalies"],
    summary="Flagged days, threshold series and (if labelled) precision and recall",
    responses={**NOT_FOUND, **NOT_BUILT},
)
def anomalies(
    dataset_id: Optional[str] = Query(None, description=DATASET_ID_HELP),
    method: AnomalyMethod = "rolling_mean_3sd",
    service: Optional[str] = Query(None, description="Omit for the daily total."),
):
    not_implemented("Step 8")


@router.get(
    "/recommendations",
    response_model=RecommendationsResponse,
    tags=["Recommendations"],
    summary="Advisory actions with evidence and estimated savings",
    responses=NOT_BUILT,
)
def recommendations(status: Optional[ReviewStatus] = Query(None, description="Filter by review status.")):
    not_implemented("Step 9")


@router.post(
    "/recommendations/{recommendation_id}/review",
    response_model=ReviewResponse,
    tags=["Recommendations"],
    summary="Record a human decision on a recommendation",
    responses={404: {"model": ErrorResponse, "description": "Recommendation not found."}, **NOT_BUILT},
)
def review_recommendation(recommendation_id: str, body: ReviewRequest):
    not_implemented("Step 9")