"""Central configuration for AgriPredict Wheat Forecast ML.

All paths are relative to the project root so the project can be moved.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

# --- Domain constants (fixed by project scope) ---
COUNTRY = "Pakistan"
PROVINCE = "Punjab"
DISTRICT = "Layyah"
TARGET_MARKET = "Layyah"          # Layyah Mandi (district main grain market)
TARGET_CROP = "Wheat"             # wheat only
CURRENCY = "PKR"
TARGET_UNIT = "PKR per 40 kg"     # primary unit
HORIZONS = (7, 30)                # only these two user-facing horizons
FORECAST_TZ = "Asia/Karachi"      # Pakistan Standard Time
SEARCH_START = "2001-01-01"       # required historical search start
AMIS_FIRST_DATE = "2007-05-09"    # earliest genuine Layyah daily quote on AMIS

# --- Paths (relative to project root) ---
DATA = ROOT / "Machine_Learning" / "Data"
RAW = DATA / "Raw"
INTERIM = DATA / "Interim"
PROCESSED = DATA / "Processed"
DATASET_TRAIN = DATA / "Training"
DATASET_VALID = DATA / "Validation"
DATASET_TEST = DATA / "Testing"
METADATA = DATA / "Metadata"
DAILY_UPDATES = DATA / "Daily_Updates"
MODELS = ROOT / "Machine_Learning" / "Models"
PRODUCTION = MODELS / "Production"
REPORTS = ROOT / "Reports"
LOGS = ROOT / "Logs"
DATABASE_DIR = ROOT / "Database"
BACKUPS = DATABASE_DIR / "Backups"
DB_PATH = Path(os.getenv("AGRIPREDICT_DB_PATH", str(DATABASE_DIR / "agripredict_wheat.db")))
# On read-only hosts (e.g. Vercel serverless) copy the database to writable /tmp.
if os.getenv("VERCEL") or not os.access(str(DB_PATH), os.W_OK):
    _tmp_db = Path("/tmp") / "agripredict_wheat.db"
    if not _tmp_db.exists() and DB_PATH.exists():
        try:
            shutil.copy2(DB_PATH, _tmp_db)
        except OSError:
            pass
    DB_PATH = _tmp_db
CONFIG_DIR = ROOT / "Config"
NOTEBOOKS = ROOT / "Machine_Learning" / "Notebooks"

TARGET_MODEL_VERSION_FILE = PRODUCTION / "active_model.json"
FORECAST_DIR = ROOT / "Machine_Learning" / "Inference" / "forecasts"
EDA_DIR = ROOT / "Machine_Learning" / "EDA"
EVAL_DIR = ROOT / "Machine_Learning" / "Evaluation"

# --- Service ---
API_HOST = os.getenv("AGRIPREDICT_API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("AGRIPREDICT_API_PORT", "8000"))
ADMIN_TOKEN = os.getenv("AGRIPREDICT_ADMIN_TOKEN", "")  # required for admin endpoints

# --- Model settings ---
RANDOM_SEED = 42
MIN_OBSERVATIONS_FOR_TRAINING = 150   # hard guard against training on tiny data
TEST_FRACTION_DAYS = 180              # untouched final test window (calendar days)
VALID_FRACTION_DAYS = 180             # validation window before test

# Data quality limits for Layyah wheat FQP (PKR per 40 kg)
PRICE_MIN_40KG = 100.0
PRICE_MAX_40KG = 50000.0


def ensure_dirs() -> None:
    for p in (RAW, INTERIM, PROCESSED, METADATA, DATASET_TRAIN, DATASET_VALID,
              DATASET_TEST, DAILY_UPDATES, PRODUCTION, REPORTS, LOGS, DATABASE_DIR,
              BACKUPS, CONFIG_DIR, FORECAST_DIR, EDA_DIR, EVAL_DIR):
        try:
            p.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass


def rel(path: Path) -> str:
    """Return a project-relative POSIX path string."""
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except Exception:
        return str(path)
