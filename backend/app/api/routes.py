"""The contract endpoints.

Every endpoint below is defined and validated, but returns HTTP 501 until the step
that implements it. Replace the body of one handler at a time; keep the signature
and response_model so the contract does not change.
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile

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

router = APIRouter()

DATASET_ID_HELP = "Dataset to use. If omitted, the most recently uploaded dataset is used."
NOT_FOUND = {404: {"model": ErrorResponse, "description": "Dataset not found."}}
NOT_BUILT = {501: {"model": ErrorResponse, "description": "Not implemented yet."}}


def not_implemented(step: str):
    raise HTTPException(status_code=501, detail=f"Not implemented yet. Planned for {step}.")


@router.post(
    "/datasets/upload",
    response_model=DatasetUploadResponse,
    tags=["Datasets"],
    summary="Validate and register a billing CSV",
    responses={422: {"model": ValidationErrorResponse, "description": "The file failed validation."},
               413: {"model": ErrorResponse, "description": "File larger than MAX_UPLOAD_MB."},
               **NOT_BUILT},
)
async def upload_dataset(file: UploadFile = File(..., description="Billing CSV (see docs/data_schema.md).")):
    not_implemented("Step 5")


@router.get(
    "/cost/summary",
    response_model=CostSummaryResponse,
    tags=["Cost"],
    summary="Totals, daily average, service breakdown and daily series",
    responses={**NOT_FOUND, **NOT_BUILT},
)
def cost_summary(
    dataset_id: Optional[str] = Query(None, description=DATASET_ID_HELP),
    start_date: Optional[date] = Query(None, description="Inclusive, YYYY-MM-DD."),
    end_date: Optional[date] = Query(None, description="Inclusive, YYYY-MM-DD."),
    service: Optional[str] = None,
    region: Optional[str] = None,
    environment: Optional[str] = None,
):
    not_implemented("Step 5")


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