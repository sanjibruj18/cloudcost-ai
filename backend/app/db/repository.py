"""Reading and writing datasets and billing records.

Collections:
  datasets         one document per uploaded file (metadata)
  billing_records  one document per (dataset, date, service) row
  counters         sequence numbers for dataset ids (ds_0001, ds_0002, ...)
"""
from datetime import datetime, timezone
from typing import Optional

import pandas as pd
from pymongo import ReturnDocument
from pymongo.database import Database

from backend.app.db.mongo import BILLING_RECORDS, COUNTERS, DATASETS
from ml.preprocessing.validation import OPTIONAL_COLUMNS, REQUIRED_COLUMNS, ValidationReport

BATCH_SIZE = 1000


class DatasetNotFound(LookupError):
    """The requested dataset (or any dataset) does not exist."""


def next_dataset_id(db: Database) -> str:
    counter = db[COUNTERS].find_one_and_update(
        {"_id": "dataset"}, {"$inc": {"seq": 1}}, upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return f"ds_{counter['seq']:04d}"


def _record_documents(dataset_id: str, billing: pd.DataFrame) -> list[dict]:
    has_type = "dataset_type" in billing.columns
    has_flag = "is_injected_anomaly" in billing.columns
    documents = []
    for row in billing.itertuples(index=False):
        doc = {
            "dataset_id": dataset_id,
            "date": row.date.to_pydatetime(),
            "service": str(row.service),
            "usage_units": float(row.usage_units),
            "cost_usd": float(row.cost_usd),
            "region": str(row.region),
            "environment": str(row.environment),
        }
        if has_type:
            doc["dataset_type"] = str(row.dataset_type)
        if has_flag:
            doc["is_injected_anomaly"] = bool(row.is_injected_anomaly)
        documents.append(doc)
    return documents


def save_dataset(
    db: Database,
    filename: str,
    billing: pd.DataFrame,
    report: ValidationReport,
    dataset_id: Optional[str] = None,
) -> dict:
    """Store a cleaned billing DataFrame and its metadata. Returns the metadata.

    If anything fails part-way, everything written for this dataset is removed.
    """
    dataset_id = dataset_id or next_dataset_id(db)
    dataset_type = str(billing["dataset_type"].iloc[0]) if "dataset_type" in billing.columns else "unknown"
    stats = report.stats
    metadata = {
        "dataset_id": dataset_id,
        "filename": filename,
        "uploaded_at": datetime.now(timezone.utc),
        "row_count": int(stats["row_count"]),
        "n_days": int(stats["n_days"]),
        "date_min": stats["date_min"],
        "date_max": stats["date_max"],
        "services": list(stats["services"]),
        "dataset_type": dataset_type,
        "warnings": list(report.warnings),
    }
    documents = _record_documents(dataset_id, billing)
    try:
        for start in range(0, len(documents), BATCH_SIZE):
            db[BILLING_RECORDS].insert_many(documents[start:start + BATCH_SIZE])
        db[DATASETS].insert_one(dict(metadata))
    except Exception:
        delete_dataset(db, dataset_id)
        raise
    return metadata


def get_dataset(db: Database, dataset_id: str) -> dict:
    doc = db[DATASETS].find_one({"dataset_id": dataset_id}, {"_id": 0})
    if doc is None:
        raise DatasetNotFound(f"Dataset '{dataset_id}' not found.")
    return doc


def get_latest_dataset(db: Database) -> dict:
    doc = db[DATASETS].find_one(
        {}, {"_id": 0}, sort=[("uploaded_at", -1), ("dataset_id", -1)]
    )
    if doc is None:
        raise DatasetNotFound("No dataset has been uploaded yet.")
    return doc


def resolve_dataset(db: Database, dataset_id: Optional[str] = None) -> dict:
    """The named dataset, or the most recently uploaded one if no id is given."""
    return get_dataset(db, dataset_id) if dataset_id else get_latest_dataset(db)


def load_billing_df(db: Database, dataset_id: str) -> pd.DataFrame:
    """Return the dataset's rows in the same shape as clean_billing() produces."""
    rows = list(db[BILLING_RECORDS].find({"dataset_id": dataset_id}, {"_id": 0, "dataset_id": 0}))
    if not rows:
        raise DatasetNotFound(f"Dataset '{dataset_id}' has no records.")
    df = pd.DataFrame(rows)
    columns = REQUIRED_COLUMNS + [c for c in OPTIONAL_COLUMNS if c in df.columns]
    return df[columns].sort_values(["date", "service"], kind="stable").reset_index(drop=True)


def delete_dataset(db: Database, dataset_id: str) -> bool:
    """Remove a dataset and its records. Returns True if the metadata existed."""
    db[BILLING_RECORDS].delete_many({"dataset_id": dataset_id})
    return db[DATASETS].delete_one({"dataset_id": dataset_id}).deleted_count > 0