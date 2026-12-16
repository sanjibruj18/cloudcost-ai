"""Checks that the development environment is ready. Run from the project root."""
import sys
from importlib import import_module
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (distribution name, import name or None to skip the import test)
PACKAGES = [
    ("fastapi", "fastapi"),
    ("uvicorn", "uvicorn"),
    ("pydantic", "pydantic"),
    ("pydantic-settings", "pydantic_settings"),
    ("python-multipart", None),
    ("pymongo", "pymongo"),
    ("python-dotenv", "dotenv"),
    ("pandas", "pandas"),
    ("numpy", "numpy"),
    ("scikit-learn", "sklearn"),
    ("statsmodels", "statsmodels"),
    ("matplotlib", "matplotlib"),
    ("joblib", "joblib"),
    ("pytest", "pytest"),
    ("httpx", "httpx"),
    ("ruff", None),
]

FOLDERS = [
    "backend/app/api", "backend/app/core", "backend/app/db",
    "backend/app/schemas", "backend/app/services", "backend/tests",
    "ml/preprocessing", "ml/forecasting", "ml/anomaly",
    "ml/recommendations", "ml/tests", "data_generator",
    "data/raw", "data/processed", "data/sample", "models", "docs", "scripts",
]

FILES = [
    ".gitignore", ".env.example", "requirements.txt",
    "requirements-dev.txt", "pytest.ini", "README.md",
]


def main() -> int:
    problems = 0

    v = sys.version_info
    print(f"Python {v.major}.{v.minor}.{v.micro}")
    if (v.major, v.minor) < (3, 10):
        print("  FAIL: Python 3.10 or newer is required (3.11/3.12 recommended).")
        problems += 1
    elif (v.major, v.minor) >= (3, 13):
        print("  WARNING: TensorFlow (needed later for LSTM) may not support this "
              "Python version. Use 3.11 or 3.12.")

    if sys.prefix == sys.base_prefix:
        print("  WARNING: virtual environment does not look active.")

    print("\nPackages:")
    for dist, module in PACKAGES:
        try:
            version = metadata.version(dist)
            if module:
                import_module(module)
            print(f"  OK    {dist} {version}")
        except metadata.PackageNotFoundError:
            print(f"  FAIL  {dist} is not installed")
            problems += 1
        except Exception as exc:  # import failed
            print(f"  FAIL  {dist}: {exc}")
            problems += 1

    print("\nFolders and files:")
    for rel in FOLDERS:
        if not (ROOT / rel).is_dir():
            print(f"  FAIL  missing folder {rel}")
            problems += 1
    for rel in FILES:
        if not (ROOT / rel).is_file():
            print(f"  FAIL  missing file {rel}")
            problems += 1
    if problems == 0:
        print("  OK    all expected folders and files exist")

    print()
    if problems:
        print(f"ENVIRONMENT CHECK FAILED: {problems} problem(s).")
        return 1
    print("ENVIRONMENT CHECK PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())