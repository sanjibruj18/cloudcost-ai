"""Exports the API contract for the frontend.

Writes docs/openapi.json (machine-readable contract) and docs/mock/*.json (one
example response per endpoint, taken from the tested examples in the schemas).
Mock files contain ILLUSTRATIVE values only, not real results.

Run from the project root, and again whenever the schemas change:
    python scripts/export_openapi.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.app.main import create_app  # noqa: E402
from backend.app.schemas.contract import EXAMPLE_MODELS, first_example  # noqa: E402

DOCS = ROOT / "docs"
MOCK_DIR = DOCS / "mock"


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    write_json(DOCS / "openapi.json", create_app().openapi())
    written = [DOCS / "openapi.json"]

    for name, model in EXAMPLE_MODELS.items():
        parsed = model.model_validate(first_example(model))   # fails if an example is invalid
        path = MOCK_DIR / f"{name}.json"
        write_json(path, json.loads(parsed.model_dump_json()))
        written.append(path)

    print("Files written:")
    for path in written:
        print(f"  {path.relative_to(ROOT)}")
    print("\nDONE")


if __name__ == "__main__":
    main()