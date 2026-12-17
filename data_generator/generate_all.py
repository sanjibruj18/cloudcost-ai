"""One command that regenerates every dataset.

Run from the project root:
    python -m data_generator.generate_all
"""
from pathlib import Path

from data_generator.config import (
    BILLING_FILENAME,
    BILLING_SAMPLE_FILENAME,
    RAW_DIR,
    RESOURCES_FILENAME,
    RESOURCES_SAMPLE_FILENAME,
    SAMPLE_DIR,
    SEED,
)
from data_generator.generate_billing import generate_billing
from data_generator.generate_resources import generate_resources

SAMPLE_LAST_DATE = "2024-03-30"  # the sample holds the first 90 days (360 rows)


def run(raw_dir: Path = RAW_DIR, sample_dir: Path = SAMPLE_DIR, seed: int = SEED) -> dict:
    """Generate and write all CSV files. Returns the DataFrames and paths."""
    raw_dir = Path(raw_dir)
    sample_dir = Path(sample_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    sample_dir.mkdir(parents=True, exist_ok=True)

    billing = generate_billing(seed)
    resources = generate_resources(seed)

    paths = {
        "billing": raw_dir / BILLING_FILENAME,
        "resources": raw_dir / RESOURCES_FILENAME,
        "billing_sample": sample_dir / BILLING_SAMPLE_FILENAME,
        "resources_sample": sample_dir / RESOURCES_SAMPLE_FILENAME,
    }
    billing.to_csv(paths["billing"], index=False)
    resources.to_csv(paths["resources"], index=False)
    billing[billing["date"] <= SAMPLE_LAST_DATE].to_csv(paths["billing_sample"], index=False)
    resources.to_csv(paths["resources_sample"], index=False)

    return {"billing": billing, "resources": resources, "paths": paths}


def main() -> None:
    result = run()
    billing, resources, paths = result["billing"], result["resources"], result["paths"]

    daily = billing.groupby("date")["cost_usd"].sum()
    spikes = billing[billing["is_injected_anomaly"]]

    print(f"Seed: {SEED}")
    print(f"Billing rows: {len(billing)} | days: {billing['date'].nunique()} "
          f"| {billing['date'].min()} to {billing['date'].max()}")
    print(f"Mean daily cost (USD): {daily.mean():.2f} | total (USD): {daily.sum():.2f}")
    print(f"\nInjected service-level spikes: {len(spikes)}")
    for row in spikes.itertuples():
        print(f"  {row.date}  {row.service:<10} cost_usd={row.cost_usd:.2f}")

    print(f"\nResources: {len(resources)}")
    print(resources["planted_issue"].value_counts().to_string())

    print("\nFiles written:")
    for name, path in paths.items():
        print(f"  {name:<17} {path}")
    print("\nDONE")


if __name__ == "__main__":
    main()