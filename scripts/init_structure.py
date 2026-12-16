"""Creates the project folder skeleton. Safe to run more than once."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Folders that are Python packages (each gets an __init__.py)
PACKAGES = [
    "backend",
    "backend/app",
    "backend/app/api",
    "backend/app/core",
    "backend/app/db",
    "backend/app/schemas",
    "backend/app/services",
    "backend/tests",
    "ml",
    "ml/preprocessing",
    "ml/forecasting",
    "ml/anomaly",
    "ml/recommendations",
    "ml/tests",
    "data_generator",
]

# Folders that only hold files (get a .gitkeep so Git tracks them)
PLAIN_DIRS = [
    "data/raw",
    "data/processed",
    "data/sample",
    "models",
    "docs",
]


def main() -> None:
    for rel in PACKAGES:
        folder = ROOT / rel
        folder.mkdir(parents=True, exist_ok=True)
        init_file = folder / "__init__.py"
        if not init_file.exists():
            init_file.touch()
            print(f"created  {rel}/__init__.py")

    for rel in PLAIN_DIRS:
        folder = ROOT / rel
        folder.mkdir(parents=True, exist_ok=True)
        keep = folder / ".gitkeep"
        if not keep.exists():
            keep.touch()
            print(f"created  {rel}/.gitkeep")

    print("Folder structure is ready.")


if __name__ == "__main__":
    main()