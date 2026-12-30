"""Build the deploy bundle (web GUI + API + trained models + database) for free hosting."""
from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Releases" / "AgriPredict_Deploy"

FILES = [
    "Dockerfile",
    ".dockerignore",
    "requirements.txt",
    "requirements-service.txt",
    "RUN_GUI.bat",
    "Database/agripredict_wheat.db",
    "Reports/Models/explanation_latest.json",
    "Reports/Data/coverage_summary.json",
    "Deployment/render.yaml",
    "Deployment/DEPLOYMENT_GUIDE.md",
]

DIRS = [
    "Config",
    "Shared",
    "Prediction_Service",
    "Machine_Learning/Models",
    "Machine_Learning/Inference",
    "Machine_Learning/Feature_Engineering",
    "Machine_Learning/Explainable_AI",
    "Machine_Learning/Automation",
    "Machine_Learning/Data/Processed",
    "Machine_Learning/Data/Metadata",
]

IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", "*.tmp", "*.log",
                                "*.db-wal", "*.db-shm", ".pytest_cache", ".DS_Store", "Thumbs.db")


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    copied = 0
    missing: list[str] = []
    for rel in FILES:
        src = ROOT / rel
        if not src.exists():
            missing.append(rel)
            continue
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1
    for rel in DIRS:
        src = ROOT / rel
        if not src.exists():
            missing.append(rel + "/")
            continue
        dst = OUT / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(src, dst, ignore=IGNORE, dirs_exist_ok=True)
        copied += sum(1 for p in dst.rglob("*") if p.is_file())

    (OUT / "README_DEPLOY.md").write_text(
        "# AgriPredict Wheat Forecast ML - deploy bundle\n\n"
        "This folder contains the web GUI, the FastAPI service, the trained models, the\n"
        "SQLite database and the processed data the service needs. It is ready for:\n\n"
        "1. Docker: `docker build -t agripredict-wheat-forecast .` then\n"
        "   `docker run --rm -p 8000:8000 agripredict-wheat-forecast`\n"
        "2. Render (free web service): push THIS folder to a GitHub repository, then in\n"
        "   Render choose New > Blueprint and pick the repository (it reads render.yaml).\n"
        "3. Hugging Face Spaces (free Docker Space): push THIS folder to a Space with Docker SDK.\n\n"
        "The daily auto-update (new price fetch + model learning) runs on a normal host\n"
        "with a writable disk (local PC or Docker). Free read-only hosts show the latest\n"
        "bundled data and forecasts with dates that move forward each day.\n\n"
        "See Deployment/DEPLOYMENT_GUIDE.md for steps.\n",
        encoding="utf-8", newline="\n",
    )
    total_size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print(f"Deploy bundle: {OUT}")
    print(f"Files copied entries: {copied}; files on disk: {sum(1 for p in OUT.rglob('*') if p.is_file())}; "
          f"size: {total_size / (1024 * 1024):.1f} MB")
    if missing:
        print("Missing (skipped): " + ", ".join(missing))


if __name__ == "__main__":
    main()
