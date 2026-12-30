"""SQLite database layer for AgriPredict Wheat Forecast ML.

- Parameterized SQL only.
- WAL journal for safe concurrent reads.
- Normalised tables for sources, quotes, observations, models, forecasts,
  monitoring and automation.
- Backup / restore / validation helpers.
"""
from __future__ import annotations

import shutil
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable

from Shared.config import DB_PATH, BACKUPS, ensure_dirs
from Shared.utils import pkt_now_iso

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS markets (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    district TEXT,
    province TEXT,
    country TEXT,
    is_target INTEGER NOT NULL DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS commodities (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    unit_original TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    publisher TEXT,
    original_provider TEXT,
    access_platform TEXT,
    url TEXT,
    coverage TEXT,
    price_definition TEXT,
    unit TEXT,
    frequency TEXT,
    cost TEXT,
    licence TEXT,
    reliability TEXT,
    research_date TEXT,
    status TEXT,
    limitations TEXT
);

CREATE TABLE IF NOT EXISTS collection_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL,
    job TEXT,
    started_at TEXT,
    finished_at TEXT,
    status TEXT,
    requests INTEGER DEFAULT 0,
    rows_added INTEGER DEFAULT 0,
    rows_skipped INTEGER DEFAULT 0,
    errors INTEGER DEFAULT 0,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS amis_dates_checked (
    source_key TEXT NOT NULL,
    market_id INTEGER NOT NULL,
    obs_date TEXT NOT NULL,
    http_status INTEGER,
    has_data INTEGER NOT NULL DEFAULT 0,
    checked_at TEXT,
    PRIMARY KEY (source_key, market_id, obs_date)
);

CREATE TABLE IF NOT EXISTS raw_quotes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_key TEXT NOT NULL,
    market_id INTEGER NOT NULL,
    commodity_id INTEGER NOT NULL,
    obs_date TEXT NOT NULL,
    min_price REAL,
    max_price REAL,
    modal_price REAL,
    quantity REAL,
    unit_original TEXT NOT NULL DEFAULT 'PKR per 100 kg',
    raw_json TEXT,
    payload_hash TEXT,
    collected_at TEXT,
    UNIQUE (source_key, market_id, commodity_id, obs_date, unit_original)
);

CREATE INDEX IF NOT EXISTS idx_raw_quotes_date ON raw_quotes (obs_date);
CREATE INDEX IF NOT EXISTS idx_raw_quotes_market ON raw_quotes (market_id, obs_date);

CREATE TABLE IF NOT EXISTS daily_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    obs_date TEXT NOT NULL,
    market_id INTEGER NOT NULL,
    commodity_id INTEGER NOT NULL,
    min_40kg REAL,
    max_40kg REAL,
    price_40kg REAL NOT NULL,
    quantity REAL,
    unit_original TEXT NOT NULL DEFAULT 'PKR per 100 kg',
    source_key TEXT NOT NULL,
    verification_status TEXT NOT NULL DEFAULT 'verified_single_source',
    revision INTEGER NOT NULL DEFAULT 0,
    created_at TEXT,
    updated_at TEXT,
    UNIQUE (obs_date, market_id, commodity_id)
);

CREATE INDEX IF NOT EXISTS idx_daily_obs_date ON daily_observations (obs_date);

CREATE TABLE IF NOT EXISTS monthly_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    market_id INTEGER NOT NULL,
    commodity_id INTEGER NOT NULL,
    mean_40kg REAL,
    median_40kg REAL,
    min_40kg REAL,
    max_40kg REAL,
    n_observations INTEGER,
    source_key TEXT,
    created_at TEXT,
    UNIQUE (year, month, market_id, commodity_id)
);

CREATE TABLE IF NOT EXISTS weather_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    obs_date TEXT NOT NULL,
    location TEXT NOT NULL,
    tmax REAL, tmin REAL, tmean REAL, rainfall_mm REAL, humidity REAL,
    source_key TEXT,
    UNIQUE (obs_date, location)
);

CREATE TABLE IF NOT EXISTS economic_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    obs_date TEXT NOT NULL,
    indicator TEXT NOT NULL,
    value REAL,
    unit TEXT,
    source_key TEXT,
    UNIQUE (obs_date, indicator)
);

CREATE TABLE IF NOT EXISTS crisis_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    start_date TEXT,
    end_date TEXT,
    description TEXT,
    source_citation TEXT,
    info_available_date TEXT
);

CREATE TABLE IF NOT EXISTS historical_corrections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    obs_date TEXT NOT NULL,
    market_id INTEGER,
    old_price REAL,
    new_price REAL,
    reason TEXT,
    source_key TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS data_quality_problems (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    obs_date TEXT,
    problem_type TEXT NOT NULL,
    description TEXT,
    severity TEXT,
    resolved INTEGER NOT NULL DEFAULT 0,
    detected_at TEXT
);

CREATE TABLE IF NOT EXISTS training_experiments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at TEXT,
    model_family TEXT,
    horizon INTEGER,
    config_json TEXT,
    metrics_json TEXT,
    artifact_path TEXT,
    status TEXT,
    duration_sec REAL
);

CREATE TABLE IF NOT EXISTS model_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL UNIQUE,
    model_name TEXT NOT NULL,
    family TEXT,
    horizon INTEGER,
    path TEXT,
    trained_at TEXT,
    train_start TEXT,
    train_end TEXT,
    features_json TEXT,
    metrics_json TEXT,
    is_production INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'candidate',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS forecast_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at TEXT NOT NULL,
    horizon INTEGER NOT NULL,
    model_version TEXT,
    latest_actual_date TEXT,
    latest_actual_price REAL,
    status TEXT NOT NULL,
    meta_json TEXT
);

CREATE TABLE IF NOT EXISTS forecast_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL REFERENCES forecast_runs(id) ON DELETE CASCADE,
    target_date TEXT NOT NULL,
    lead_day INTEGER NOT NULL,
    predicted_price REAL,
    lower_interval REAL,
    upper_interval REAL
);

CREATE TABLE IF NOT EXISTS actual_vs_predicted (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    forecast_value_id INTEGER UNIQUE REFERENCES forecast_values(id) ON DELETE CASCADE,
    target_date TEXT NOT NULL,
    actual_price REAL NOT NULL,
    abs_error REAL,
    pct_error REAL,
    evaluated_at TEXT
);

CREATE TABLE IF NOT EXISTS retraining_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at TEXT,
    trigger TEXT,
    old_version TEXT,
    new_version TEXT,
    decision TEXT,
    details_json TEXT
);

CREATE TABLE IF NOT EXISTS automation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_at TEXT,
    job TEXT,
    status TEXT,
    details_json TEXT
);
"""

DEFAULT_MARKETS = [
    (16, "Layyah", "Layyah", "Punjab", "Pakistan", 1, "Target market. AMIS district market id 16."),
    (77, "Fatehpur", "Layyah", "Punjab", "Pakistan", 0, "Supporting market inside District Layyah (AMIS id 77)."),
    (9, "Bhakkar", "Bhakkar", "Punjab", "Pakistan", 0, "Supporting nearby district market (AMIS id 9)."),
    (19, "Muzaffargarh", "Muzaffargarh", "Punjab", "Pakistan", 0, "Supporting nearby district market (AMIS id 19)."),
    (36, "DG Khan", "Dera Ghazi Khan", "Punjab", "Pakistan", 0, "Supporting nearby district market (AMIS id 36)."),
    (64, "Jhang", "Jhang", "Punjab", "Pakistan", 0, "Supporting nearby district market (AMIS id 64)."),
]

DEFAULT_COMMODITIES = [(1, "Wheat", "PKR per 100 kg", "AMIS commodity id 1")]


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = Path(db_path or DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(path), timeout=30)
    con.row_factory = sqlite3.Row
    try:
        con.execute("PRAGMA journal_mode=WAL")
    except sqlite3.OperationalError:
        try:
            con.execute("PRAGMA journal_mode=DELETE")
        except sqlite3.OperationalError:
            pass
    try:
        con.execute("PRAGMA foreign_keys=ON")
    except sqlite3.OperationalError:
        pass
    return con


@contextmanager
def transaction(con: sqlite3.Connection):
    try:
        con.execute("BEGIN")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise


def init_db(db_path: Path | None = None) -> sqlite3.Connection:
    ensure_dirs()
    con = connect(db_path)
    con.executescript(SCHEMA)
    with transaction(con):
        con.executemany(
            "INSERT OR IGNORE INTO markets (id,name,district,province,country,is_target,notes) VALUES (?,?,?,?,?,?,?)",
            DEFAULT_MARKETS,
        )
        con.executemany(
            "INSERT OR IGNORE INTO commodities (id,name,unit_original,notes) VALUES (?,?,?,?)",
            DEFAULT_COMMODITIES,
        )
    return con


def check_integrity(db_path: Path | None = None) -> dict:
    con = connect(db_path)
    try:
        ok = con.execute("PRAGMA integrity_check").fetchone()[0]
        tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        counts = {}
        for t in tables:
            counts[t] = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        return {"integrity": ok, "tables": counts}
    finally:
        con.close()


def backup_db(db_path: Path | None = None, dest: Path | None = None) -> Path:
    src = Path(db_path or DB_PATH)
    BACKUPS.mkdir(parents=True, exist_ok=True)
    if dest is None:
        stamp = pkt_now_iso().replace(":", "").replace("-", "").replace("+", "_")
        dest = BACKUPS / f"agripredict_wheat_{stamp}.db"
    dst = sqlite3.connect(str(dest))
    s = sqlite3.connect(str(src))
    try:
        s.backup(dst)
    finally:
        dst.close()
        s.close()
    return dest


def restore_db(backup_path: Path, db_path: Path | None = None) -> Path:
    target = Path(db_path or DB_PATH)
    if not Path(backup_path).exists():
        raise FileNotFoundError(f"Backup not found: {backup_path}")
    shutil.copy2(backup_path, target)
    return target


def insert_raw_quote(con: sqlite3.Connection, row: dict) -> bool:
    """Insert a raw quote. Return True if inserted, False if duplicate."""
    cur = con.execute(
        """INSERT OR IGNORE INTO raw_quotes
        (source_key, market_id, commodity_id, obs_date, min_price, max_price, modal_price,
         quantity, unit_original, raw_json, payload_hash, collected_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            row["source_key"], row["market_id"], row["commodity_id"], row["obs_date"],
            row.get("min_price"), row.get("max_price"), row.get("modal_price"),
            row.get("quantity"), row.get("unit_original", "PKR per 100 kg"),
            row.get("raw_json"), row.get("payload_hash"), row.get("collected_at"),
        ),
    )
    return cur.rowcount == 1


def upsert_daily_observation(con: sqlite3.Connection, row: dict) -> str:
    """Insert or revise a daily verified observation. Returns 'inserted'|'revised'|'unchanged'."""
    existing = con.execute(
        "SELECT id, price_40kg, revision FROM daily_observations WHERE obs_date=? AND market_id=? AND commodity_id=?",
        (row["obs_date"], row["market_id"], row["commodity_id"]),
    ).fetchone()
    now = pkt_now_iso()
    if existing is None:
        con.execute(
            """INSERT INTO daily_observations
            (obs_date, market_id, commodity_id, min_40kg, max_40kg, price_40kg, quantity,
             unit_original, source_key, verification_status, revision, created_at, updated_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                row["obs_date"], row["market_id"], row["commodity_id"],
                row.get("min_40kg"), row.get("max_40kg"), row["price_40kg"],
                row.get("quantity"), row.get("unit_original", "PKR per 100 kg"),
                row["source_key"], row.get("verification_status", "verified_single_source"),
                0, now, now,
            ),
        )
        return "inserted"
    if abs(existing["price_40kg"] - row["price_40kg"]) > 1e-6:
        con.execute(
            "INSERT INTO historical_corrections (obs_date, market_id, old_price, new_price, reason, source_key, created_at) VALUES (?,?,?,?,?,?,?)",
            (row["obs_date"], row["market_id"], existing["price_40kg"], row["price_40kg"], "source revision", row["source_key"], now),
        )
        con.execute(
            """UPDATE daily_observations SET min_40kg=?, max_40kg=?, price_40kg=?, quantity=?,
               revision=revision+1, updated_at=? WHERE id=?""",
            (row.get("min_40kg"), row.get("max_40kg"), row["price_40kg"], row.get("quantity"), now, existing["id"]),
        )
        return "revised"
    return "unchanged"


def query_df(sql: str, params: Iterable | None = None, db_path: Path | None = None):
    import pandas as pd
    con = connect(db_path)
    try:
        return pd.read_sql_query(sql, con, params=tuple(params or ()))
    finally:
        con.close()
