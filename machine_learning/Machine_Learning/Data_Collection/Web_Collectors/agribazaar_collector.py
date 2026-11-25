"""AgriBazaar Pakistan daily Layyah wheat rate collector (web collector).

Source: https://agribazaar.com.pk/mandi-rates/wheat/layyah
The public page shows the latest Layyah Ghalla Mandi wheat wholesale rate and a
short daily history table (date, PKR per 40 kg, auction range, status).

AMIS Punjab stopped reporting Layyah wheat after 2026-11-12. This collector adds
the newer public Layyah quotes (December 2026) so the dashboard shows the
current market price. Official AMIS rows are never overwritten: a date that
already exists from another source is skipped.

Run:
    .venv/Scripts/python.exe Machine_Learning/Data_Collection/Web_Collectors/agribazaar_collector.py
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared import db
from Shared.utils import pkt_now_iso, setup_logger, sha256_text

BASE = "https://agribazaar.com.pk/mandi-rates/wheat/layyah"
SOURCE_KEY = "agribazaar_web"
MARKET_ID = 16
COMMODITY_ID = 1
UNIT = "PKR per 40 kg"
MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


def build_opener() -> urllib.request.OpenerDirector:
    op = urllib.request.build_opener()
    op.addheaders = [
        ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AgriPredict academic data collector"),
        ("Accept-Language", "en-US,en;q=0.9"),
    ]
    return op


def _cells(row_html: str) -> list[str]:
    out = []
    for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row_html, flags=re.S):
        t = htmllib.unescape(re.sub(r"<[^>]+>", "", c)).replace("\xa0", " ")
        out.append(re.sub(r"\s+", " ", t).strip())
    return out


def _parse_date(text: str) -> str | None:
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3,9})\s+(\d{4})", text)
    if not m:
        return None
    mon = MONTHS.get(m.group(2)[:3].lower())
    if not mon:
        return None
    try:
        return datetime(int(m.group(3)), mon, int(m.group(1))).date().isoformat()
    except ValueError:
        return None


def _parse_rate(text: str) -> float | None:
    m = re.search(r"([\d,]+(?:\.\d+)?)", text.replace("PKR", ""))
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


def parse_history(page: str) -> list[dict]:
    """Parse the Layyah wheat history table into one daily quote per date."""
    by_date: dict[str, list[dict]] = {}
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page, flags=re.S):
        cells = _cells(tr)
        if len(cells) < 3:
            continue
        date = _parse_date(cells[0])
        if not date:
            continue
        unit = cells[1].upper().replace(" ", "")
        if "40" not in unit:
            continue
        rate = _parse_rate(cells[2])
        if rate is None or rate <= 0:
            continue
        lo = hi = None
        rng = re.findall(r"\d[\d,]*(?:\.\d+)?", cells[3]) if len(cells) > 3 else []
        if len(rng) >= 2:
            lo, hi = float(rng[0].replace(",", "")), float(rng[1].replace(",", ""))
        by_date.setdefault(date, []).append({"rate": rate, "min": lo, "max": hi})
    rows = []
    for date in sorted(by_date):
        entries = by_date[date]
        rates = sorted(e["rate"] for e in entries)
        mid = len(rates) // 2
        price = rates[mid] if len(rates) % 2 else (rates[mid - 1] + rates[mid]) / 2.0
        lows = [e["min"] for e in entries if e["min"] is not None]
        highs = [e["max"] for e in entries if e["max"] is not None]
        rows.append({
            "obs_date": date, "price_40kg": round(price, 2),
            "min_40kg": round(min(lows), 2) if lows else None,
            "max_40kg": round(max(highs), 2) if highs else None,
            "entries": len(entries),
        })
    return rows


def fetch_page(timeout: int = 30) -> str:
    return build_opener().open(BASE, timeout=timeout).read().decode("utf-8", "ignore")


def ensure_source(con) -> None:
    con.execute(
        """INSERT OR IGNORE INTO sources
        (source_key, name, publisher, original_provider, access_platform, url, coverage, price_definition,
         unit, frequency, cost, licence, reliability, research_date, status, limitations)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (SOURCE_KEY, "AgriBazaar Pakistan Layyah wheat mandi rate page", "AgriBazaar Pakistan",
         "AgriBazaar Pakistan (commercial mandi rate page)", "Public website", BASE,
         "Latest Layyah wheat quotes (short daily history table, Dec 2026)", "Wholesale auction rate (PKR per 40 kg)",
         UNIT, "Daily (market days)", "Free", "AgriBazaar terms", "Commercial platform; level differs from AMIS quotes",
         pkt_now_iso()[:10], "active",
         "Aggregator, not an official government source. Used only to add newer Layyah quotes that AMIS has not published."),
    )


def import_rows(con, rows: list[dict], log) -> dict:
    stats = {"rows": len(rows), "added": 0, "skipped_amis": 0, "updated": 0}
    ensure_source(con)
    cur = con.execute(
        "INSERT INTO collection_runs (source_key, job, started_at, status) VALUES (?,?,?,?)",
        (SOURCE_KEY, "daily_latest_layyah", pkt_now_iso(), "running"),
    )
    run_id = cur.lastrowid
    for r in rows:
        existing = con.execute(
            "SELECT id, source_key FROM daily_observations WHERE obs_date=? AND market_id=? AND commodity_id=?",
            (r["obs_date"], MARKET_ID, COMMODITY_ID),
        ).fetchone()
        if existing is not None and existing["source_key"] != SOURCE_KEY:
            # Keep the official AMIS quote for this date.
            stats["skipped_amis"] += 1
            continue
        raw_json = json.dumps(r, sort_keys=True)
        db.insert_raw_quote(con, {
            "source_key": SOURCE_KEY, "market_id": MARKET_ID, "commodity_id": COMMODITY_ID,
            "obs_date": r["obs_date"], "min_price": r["min_40kg"], "max_price": r["max_40kg"],
            "modal_price": r["price_40kg"], "quantity": None, "unit_original": UNIT,
            "raw_json": raw_json, "payload_hash": sha256_text(raw_json), "collected_at": pkt_now_iso(),
        })
        obs = {
            "obs_date": r["obs_date"], "market_id": MARKET_ID, "commodity_id": COMMODITY_ID,
            "min_40kg": r["min_40kg"], "max_40kg": r["max_40kg"], "price_40kg": r["price_40kg"],
            "quantity": None, "unit_original": UNIT, "source_key": SOURCE_KEY,
            "verification_status": "verified_single_source",
        }
        action = db.upsert_daily_observation(con, obs)
        if existing is None:
            stats["added"] += 1
        elif action == "revised":
            stats["updated"] += 1
    con.execute(
        "UPDATE collection_runs SET finished_at=?, status=?, requests=1, rows_added=?, rows_skipped=?, errors=0 WHERE id=?",
        (pkt_now_iso(), "completed", stats["added"], stats["skipped_amis"], run_id),
    )
    con.commit()
    if log:
        log.info("agribazaar: %s", stats)
    return stats


def collect_latest(con=None, logger=None) -> dict:
    log = logger or setup_logger("agribazaar_collector", "collection.log")
    own = con is None
    con = con or db.init_db()
    try:
        page = fetch_page()
        rows = parse_history(page)
        if not rows:
            return {"source": SOURCE_KEY, "rows": 0, "added": 0, "note": "no rows parsed"}
        stats = import_rows(con, rows, log)
        stats["latest_date"] = rows[-1]["obs_date"]
        stats["latest_price_40kg"] = rows[-1]["price_40kg"]
        return stats
    finally:
        if own:
            con.close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Collect latest Layyah wheat quotes from AgriBazaar")
    ap.parse_args(argv)
    print(json.dumps(collect_latest(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
