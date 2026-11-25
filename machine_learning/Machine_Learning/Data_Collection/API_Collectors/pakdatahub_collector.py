"""PakDataHub authorized API importer (requires user-provided API key).

Use only with a PakDataHub account/API key that is permitted for the requested
history window. The key is read from the environment variable PAKDATAHUB_API_KEY
(put it in .env). Without a key this importer stops and prints an explanation.

Endpoint reference (verified docs, 2026-12-29):
  GET https://api.pakdatahub.com/v1/agri/prices?commodity=1&market=16&from=...&to=...&format=json
  Header: X-API-Key: <key>
Unit: pkr_per_100kg (converted to PKR per 40 kg by multiplying by 0.4).

Run:
  set PAKDATAHUB_API_KEY=...   (or add to .env)
  .venv/Scripts/python.exe Machine_Learning/Data_Collection/API_Collectors/pakdatahub_collector.py --from 2026-01-01 --to 2026-12-29
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from Shared import db
from Shared.config import RAW
from Shared.utils import pkt_now_iso, setup_logger, sha256_text

API_URL = "https://api.pakdatahub.com/v1/agri/prices"
SOURCE_KEY = "pakdatahub_api"
MARKET_ID = 16
COMMODITY_ID = 1


def fetch(start: str, end: str, api_key: str) -> dict:
    params = {"commodity": str(COMMODITY_ID), "market": str(MARKET_ID), "from": start, "to": end,
              "format": "json", "limit": "10000", "sort": "asc"}
    url = API_URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"X-API-Key": api_key, "User-Agent": "AgriPredict academic importer"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def import_rows(payload: dict, log) -> dict:
    con = db.init_db()
    stats = {"rows": 0, "added": 0, "skipped": 0}
    for row in payload.get("data", []):
        fqp = row.get("fqp")
        if fqp is None:
            stats["skipped"] += 1
            continue
        date = row["date"]
        unit = row.get("unit", "pkr_per_100kg")
        factor = 1.0 if unit == "pkr_per_100kg" else None
        if factor is None:
            stats["skipped"] += 1
            log.warning("unsupported unit %s on %s", unit, date)
            continue
        raw_json = json.dumps(row, sort_keys=True)
        raw = {"source_key": SOURCE_KEY, "market_id": MARKET_ID, "commodity_id": COMMODITY_ID, "obs_date": date,
               "min_price": row.get("min"), "max_price": row.get("max"), "modal_price": fqp, "quantity": row.get("quantity"),
               "unit_original": "PKR per 100 kg", "raw_json": raw_json, "payload_hash": sha256_text(raw_json),
               "collected_at": pkt_now_iso()}
        inserted = db.insert_raw_quote(con, raw)
        obs = {"obs_date": date, "market_id": MARKET_ID, "commodity_id": COMMODITY_ID,
               "min_40kg": round(row["min"] * 0.4, 2) if row.get("min") is not None else None,
               "max_40kg": round(row["max"] * 0.4, 2) if row.get("max") is not None else None,
               "price_40kg": round(float(fqp) * 0.4, 2), "quantity": row.get("quantity"),
               "unit_original": "PKR per 100 kg", "source_key": SOURCE_KEY,
               "verification_status": "verified_api_single_source"}
        db.upsert_daily_observation(con, obs)
        stats["rows"] += 1
        stats["added"] += 1 if inserted else 0
    con.commit(); con.close()
    return stats


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", required=True)
    ap.add_argument("--to", dest="end", required=True)
    ap.add_argument("--raw-out", default=str(RAW / "Layyah_Mandi" / "pakdatahub_api_response.json"))
    args = ap.parse_args()
    key = os.getenv("PAKDATAHUB_API_KEY", "").strip()
    log = setup_logger("pakdatahub", "collection.log")
    if not key:
        print("PAKDATAHUB_API_KEY is not set. Create an account at https://pakdatahub.com, get an API key, add it to .env, then run again. "
              "Note: the free plan gives 500 calls/month and the last year of history; deeper history needs a paid plan (user decision).")
        return 2
    payload = fetch(args.start, args.end, key)
    Path(args.raw_out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.raw_out).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    stats = import_rows(payload, log)
    log.info("pakdatahub import: %s", stats)
    print(stats)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
