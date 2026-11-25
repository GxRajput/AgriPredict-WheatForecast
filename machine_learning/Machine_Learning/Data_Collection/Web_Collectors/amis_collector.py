"""Official AMIS Punjab daily wholesale price collector (web collector).

Source: http://www.amis.pk/ViewPrices.aspx?searchType=1&commodityId=<market_id>
        Agriculture Marketing Information Service (AMIS), Punjab, Pakistan.
This page is an official public wholesale price sheet (ASP.NET WebForms).
For a chosen date it shows, for each commodity traded in that market:
Min, Max, FQP (modal) price in PKR per 100 kg and arrival quantity.

This collector:
- fetches Layyah market (id 16) wheat (commodity id 1) for a date range,
- stores raw rows and verified daily observations in SQLite,
- keeps a per-date checkpoint (amis_dates_checked) for resumable runs,
- writes incremental CSV checkpoints,
- uses one sequential worker with retries, backoff and polite delay.

Run:
    .venv/Scripts/python.exe Machine_Learning/Data_Collection/Web_Collectors/amis_collector.py \
        --market-id 16 --start 2007-05-09 --end today
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared import db
from Shared.config import RAW, ensure_dirs
from Shared.utils import pkt_now_iso, setup_logger, sha256_text

BASE = "http://www.amis.pk/ViewPrices.aspx?searchType=1&commodityId={market_id}"
SOURCE_KEY = "amis_punjab_web"
COMMODITY_ID = 1  # Wheat on AMIS
UNIT_ORIGINAL = "PKR per 100 kg"
WHEAT_NAME = "Wheat"


def build_opener() -> urllib.request.OpenerDirector:
    op = urllib.request.build_opener()
    op.addheaders = [
        ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AgriPredict academic data collector"),
        ("Accept-Language", "en-US,en;q=0.9"),
    ]
    return op


def hidden_fields(page: str) -> dict:
    fields = {}
    for m in re.finditer(r'<input[^>]*type="hidden"[^>]*>', page):
        tag = m.group(0)
        nm = re.search(r'name="([^"]+)"', tag)
        val = re.search(r'value="([^"]*)"', tag)
        if nm:
            fields[nm.group(1)] = htmllib.unescape(val.group(1)) if val else ""
    return fields


def wheat_checkbox_name(page: str) -> str | None:
    """Find the checkbox name for Wheat (value=1) in the commodity list."""
    m = re.search(r'<input[^>]*name="(ctl00\$cphPage\$ListBox2\$\d+)"[^>]*value="1"[^>]*>', page)
    return m.group(1) if m else None


def parse_number(cell: str):
    s = re.sub(r"<[^>]+>", "", cell)
    s = htmllib.unescape(s).replace("\xa0", " ").strip()
    if not s or s in ("-", "–", "N/A"):
        return None
    s = s.replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


def parse_wheat_row(page: str) -> tuple[str | None, dict | None]:
    """Return (dated_str, {min,max,fqp,quantity}) for Wheat from the price table."""
    clean = re.sub(r"<script.*?</script>", "", page, flags=re.S)
    clean = re.sub(r"<style.*?</style>", "", clean, flags=re.S)
    dated = None
    m = re.search(r"Dated:?\s*(?:&nbsp;)?\s*([0-9]{2}-[0-9]{2}-[0-9]{4})", clean)
    if m:
        dated = m.group(1)
    for table in re.findall(r"<table.*?</table>", clean, flags=re.S):
        if "Dated" not in table and "Graph" not in table:
            continue
        for tr in re.findall(r"<tr.*?</tr>", table, flags=re.S):
            cells = [htmllib.unescape(re.sub(r"<[^>]+>", "", c)).replace("\xa0", " ").strip()
                     for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, flags=re.S)]
            if not cells:
                continue
            # Row layout can be [index+name, Graph, Min, Max, FQP, Quantity]
            # or [index, name, Graph, Min, Max, FQP, Quantity].
            name_idx = None
            for i, c in enumerate(cells):
                if re.fullmatch(r"(?:\d+\s*)?" + WHEAT_NAME, c):
                    name_idx = i
                    break
            if name_idx is None:
                continue
            graph_idx = next((j for j in range(name_idx + 1, min(name_idx + 3, len(cells))) if cells[j] == "Graph"), None)
            if graph_idx is None:
                continue
            vals = cells[graph_idx + 1:]
            nums = [parse_number(v) for v in vals[:4]]
            if len(nums) < 3:
                continue
            return dated, {
                "min_price": nums[0],
                "max_price": nums[1],
                "modal_price": nums[2],
                "quantity": nums[3] if len(nums) > 3 else None,
            }
    return dated, None


class AmisCollector:
    def __init__(self, con, market_id: int = 16, delay: float = 0.25, timeout: int = 30,
                 logger=None, save_every: int = 25):
        self.con = con
        self.market_id = market_id
        self.delay = delay
        self.timeout = timeout
        self.log = logger or setup_logger("amis_collector", "collection.log")
        self.opener = build_opener()
        self.url = BASE.format(market_id=market_id)
        self.page = None
        self.fields = None
        self.wheat_field = None
        self.save_every = save_every
        self.pending = 0

    def _load_form(self) -> None:
        for attempt in range(1, 5):
            try:
                self.page = self.opener.open(self.url, timeout=self.timeout).read().decode("utf-8", "ignore")
                self.fields = hidden_fields(self.page)
                self.wheat_field = wheat_checkbox_name(self.page)
                if self.fields.get("__VIEWSTATE"):
                    return
            except Exception as e:  # network errors
                self.log.warning("GET form failed (attempt %s): %s", attempt, e)
            time.sleep(2 ** attempt)
        raise RuntimeError("Could not load AMIS form page")

    def fetch_date(self, d: date) -> tuple[str, dict | None, str]:
        """POST the form for date d. Returns (status, wheat_data, dated_str)."""
        payload = dict(self.fields or {})
        payload["ctl00$cphPage$DateTextBox"] = d.strftime("%m/%d/%Y")
        payload["ctl00$cphPage$ReminderButton"] = "Show prices"
        payload["ctl00$cphPage$height"] = ""
        payload["ctl00$cphPage$myInput"] = ""
        if self.wheat_field:
            payload[self.wheat_field] = "1"
        data = urllib.parse.urlencode(payload).encode()
        req = urllib.request.Request(self.url, data=data, headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Referer": self.url,
        })
        page = self.opener.open(req, timeout=self.timeout).read().decode("utf-8", "ignore")
        dated, wheat = parse_wheat_row(page)
        # Refresh viewstate so long runs stay valid.
        new_fields = hidden_fields(page)
        if new_fields.get("__VIEWSTATE"):
            self.fields = new_fields
        has_real = bool(wheat and wheat.get("modal_price") is not None and wheat.get("min_price") is not None and wheat.get("max_price") is not None)
        return ("has_data" if has_real else "no_data"), wheat, dated or ""

    def ensure_source(self) -> None:
        self.con.execute(
            """INSERT OR IGNORE INTO sources
            (source_key, name, publisher, original_provider, access_platform, url, coverage, price_definition,
             unit, frequency, cost, licence, reliability, research_date, status, limitations)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                SOURCE_KEY, "AMIS Punjab daily wholesale price list", "Agriculture Marketing Information Service, Punjab",
                "Market Committee Layyah via AMIS", "Official website (public page)",
                "http://www.amis.pk/ViewPrices.aspx?searchType=1&commodityId=%d" % self.market_id,
                "Online daily data from 2007-05-09 to present", "Wholesale auction price (Min, Max, FQP/modal)",
                "PKR per 100 kg", "Daily (market days)", "Free", "Public government publication",
                "Official government source", pkt_now_iso()[:10], "active",
                "HTTPS endpoint fails on some networks; plain HTTP works. No API key.",
            ),
        )

    def collect(self, start: date, end: date) -> dict:
        ensure_dirs()
        self.ensure_source()
        cur = self.con.execute(
            "INSERT INTO collection_runs (source_key, job, started_at, status) VALUES (?,?,?,?)",
            (SOURCE_KEY, f"daily_history_market_{self.market_id}", pkt_now_iso(), "running"),
        )
        run_id = cur.lastrowid
        self.con.commit()

        out_dir = RAW / ("Layyah_Mandi" if self.market_id == 16 else "Supporting_Mandis") / "amis_daily"
        out_dir.mkdir(parents=True, exist_ok=True)
        csv_path = out_dir / f"amis_market_{self.market_id}_quotes.csv"
        if not csv_path.exists():
            csv_path.write_text("obs_date,market_id,min_price,max_price,modal_price,quantity,collected_at\n", encoding="utf-8")

        stats = {"requests": 0, "added": 0, "skipped": 0, "errors": 0, "has_data": 0}
        checked = {
            r[0] for r in self.con.execute(
                "SELECT obs_date FROM amis_dates_checked WHERE source_key=? AND market_id=?",
                (SOURCE_KEY, self.market_id),
            )
        }
        self._load_form()
        total_days = (end - start).days + 1
        d = start
        idx = 0
        try:
            while d <= end:
                iso = d.isoformat()
                idx += 1
                if iso in checked:
                    stats["skipped"] += 1
                    d += timedelta(days=1)
                    continue
                status, wheat, dated = "error", None, ""
                for attempt in range(1, 4):
                    try:
                        status, wheat, dated = self.fetch_date(d)
                        self.con.execute(
                            "INSERT OR REPLACE INTO amis_dates_checked (source_key, market_id, obs_date, http_status, has_data, checked_at) VALUES (?,?,?,?,?,?)",
                            (SOURCE_KEY, self.market_id, iso, 200, 1 if (wheat and wheat.get("modal_price") is not None) else 0, pkt_now_iso()),
                        )
                        break
                    except Exception as e:
                        stats["errors"] += 1
                        self.log.warning("date %s attempt %s failed: %s", iso, attempt, e)
                        time.sleep(2 * attempt)
                        try:
                            self._load_form()
                        except Exception:
                            pass
                        status, wheat = "error", None
                stats["requests"] += 1
                if status == "has_data" and wheat and wheat.get("modal_price") is not None:
                    rows = [("min_price", wheat["min_price"]), ("max_price", wheat["max_price"]),
                            ("modal_price", wheat["modal_price"]), ("quantity", wheat["quantity"])]
                    if all(v is not None and v > 0 for _, v in rows[:3]):
                        raw_json = json.dumps({"obs_date": iso, "market_id": self.market_id, **wheat})
                        row = {
                            "source_key": SOURCE_KEY, "market_id": self.market_id, "commodity_id": COMMODITY_ID,
                            "obs_date": iso, "min_price": wheat["min_price"], "max_price": wheat["max_price"],
                            "modal_price": wheat["modal_price"], "quantity": wheat["quantity"],
                            "unit_original": UNIT_ORIGINAL, "raw_json": raw_json,
                            "payload_hash": sha256_text(raw_json), "collected_at": pkt_now_iso(),
                        }
                        inserted = db.insert_raw_quote(self.con, row)
                        # PKR per 40 kg = original (per 100 kg) * 0.4
                        obs = {
                            "obs_date": iso, "market_id": self.market_id, "commodity_id": COMMODITY_ID,
                            "min_40kg": round(wheat["min_price"] * 0.4, 2) if wheat["min_price"] is not None else None,
                            "max_40kg": round(wheat["max_price"] * 0.4, 2) if wheat["max_price"] is not None else None,
                            "price_40kg": round(wheat["modal_price"] * 0.4, 2),
                            "quantity": wheat["quantity"], "unit_original": UNIT_ORIGINAL, "source_key": SOURCE_KEY,
                        }
                        db.upsert_daily_observation(self.con, obs)
                        if inserted:
                            stats["added"] += 1
                            with open(csv_path, "a", encoding="utf-8") as f:
                                f.write(f"{iso},{self.market_id},{wheat['min_price']},{wheat['max_price']},{wheat['modal_price']},{wheat['quantity']},{pkt_now_iso()}\n")
                        stats["has_data"] += 1
                        self.pending += 1
                        if self.pending >= self.save_every:
                            self.con.commit()
                            self.pending = 0
                elif status == "no_data":
                    pass
                # periodic commit for checked markers
                if idx % 5 == 0:
                    self.con.commit()
                if idx % 250 == 0:
                    self.log.info("market %s: %s/%s days, added=%s has_data=%s errors=%s",
                                  self.market_id, idx, total_days, stats["added"], stats["has_data"], stats["errors"])
                d += timedelta(days=1)
                if self.delay:
                    time.sleep(self.delay)
            self.con.execute(
                "UPDATE collection_runs SET finished_at=?, status=?, requests=?, rows_added=?, rows_skipped=?, errors=? WHERE id=?",
                (pkt_now_iso(), "completed", stats["requests"], stats["added"], stats["skipped"], stats["errors"], run_id),
            )
            self.con.commit()
        except KeyboardInterrupt:
            self.con.execute("UPDATE collection_runs SET finished_at=?, status='interrupted', requests=?, rows_added=?, rows_skipped=?, errors=? WHERE id=?",
                             (pkt_now_iso(), stats["requests"], stats["added"], stats["skipped"], stats["errors"], run_id))
            self.con.commit()
            raise
        return stats


    def store_quote(self, iso: str, wheat: dict | None) -> bool:
        """Store one genuine quote (raw + daily). Return True if newly inserted."""
        if not wheat or wheat.get("modal_price") is None:
            return False
        if not all(wheat.get(k) is not None and wheat.get(k) > 0 for k in ("min_price", "max_price", "modal_price")):
            return False
        raw_json = json.dumps({"obs_date": iso, "market_id": self.market_id, **wheat})
        row = {
            "source_key": SOURCE_KEY, "market_id": self.market_id, "commodity_id": COMMODITY_ID,
            "obs_date": iso, "min_price": wheat["min_price"], "max_price": wheat["max_price"],
            "modal_price": wheat["modal_price"], "quantity": wheat["quantity"],
            "unit_original": UNIT_ORIGINAL, "raw_json": raw_json,
            "payload_hash": sha256_text(raw_json), "collected_at": pkt_now_iso(),
        }
        inserted = db.insert_raw_quote(self.con, row)
        obs = {
            "obs_date": iso, "market_id": self.market_id, "commodity_id": COMMODITY_ID,
            "min_40kg": round(wheat["min_price"] * 0.4, 2),
            "max_40kg": round(wheat["max_price"] * 0.4, 2),
            "price_40kg": round(wheat["modal_price"] * 0.4, 2),
            "quantity": wheat["quantity"], "unit_original": UNIT_ORIGINAL, "source_key": SOURCE_KEY,
        }
        db.upsert_daily_observation(self.con, obs)
        return inserted

    def collect_threaded(self, start: date, end: date, workers: int = 8) -> dict:
        """Bulk history collection with a small fixed worker pool and sequential DB writes."""
        import threading
        from concurrent.futures import ThreadPoolExecutor, as_completed
        ensure_dirs()
        self.ensure_source()
        cur = self.con.execute(
            "INSERT INTO collection_runs (source_key, job, started_at, status) VALUES (?,?,?,?)",
            (SOURCE_KEY, f"bulk_history_market_{self.market_id}_workers{workers}", pkt_now_iso(), "running"),
        )
        run_id = cur.lastrowid
        self.con.commit()
        checked = {r[0] for r in self.con.execute(
            "SELECT obs_date FROM amis_dates_checked WHERE source_key=? AND market_id=?",
            (SOURCE_KEY, self.market_id))}
        pending = []
        d = start
        while d <= end:
            if d.isoformat() not in checked:
                pending.append(d)
            d += timedelta(days=1)
        if getattr(self, "reverse", False):
            pending.sort(reverse=True)
        self.log.info("bulk market %s: %s dates pending, %s workers", self.market_id, len(pending), workers)
        out_dir = RAW / ("Layyah_Mandi" if self.market_id == 16 else "Supporting_Mandis") / "amis_daily"
        out_dir.mkdir(parents=True, exist_ok=True)
        csv_path = out_dir / f"amis_market_{self.market_id}_quotes.csv"
        if not csv_path.exists():
            csv_path.write_text("obs_date,market_id,min_price,max_price,modal_price,quantity,collected_at\n", encoding="utf-8")
        tls = threading.local()

        def fetch(day: date):
            if not hasattr(tls, "fields"):
                tls.opener = build_opener()
                tls.fields = None
                tls.wheat_field = None
            for attempt in range(1, 4):
                try:
                    if not tls.fields:
                        page = tls.opener.open(self.url, timeout=self.timeout).read().decode("utf-8", "ignore")
                        tls.fields = hidden_fields(page)
                        tls.wheat_field = wheat_checkbox_name(page)
                    payload = dict(tls.fields)
                    payload["ctl00$cphPage$DateTextBox"] = day.strftime("%m/%d/%Y")
                    payload["ctl00$cphPage$ReminderButton"] = "Show prices"
                    if tls.wheat_field:
                        payload[tls.wheat_field] = "1"
                    req = urllib.request.Request(self.url, data=urllib.parse.urlencode(payload).encode(),
                                                 headers={"Content-Type": "application/x-www-form-urlencoded", "Referer": self.url})
                    page = tls.opener.open(req, timeout=self.timeout).read().decode("utf-8", "ignore")
                    dated, wheat = parse_wheat_row(page)
                    nf = hidden_fields(page)
                    if nf.get("__VIEWSTATE"):
                        tls.fields = nf
                    has_real = bool(wheat and wheat.get("modal_price") is not None)
                    return day, ("has_data" if has_real else "no_data"), wheat, dated or ""
                except Exception as e:
                    tls.fields = None
                    if attempt == 3:
                        return day, "error", None, str(e)[:200]
                    time.sleep(1.5 * attempt)
            return day, "error", None, ""

        stats = {"requests": 0, "added": 0, "skipped": 0, "errors": 0, "has_data": 0}
        n = 0
        if workers <= 1:
            class _Done:
                def __init__(self, value): self._v = value
                def result(self): return self._v
            def _seq():
                for day in pending:
                    yield _Done(fetch(day))
                    if self.delay:
                        time.sleep(self.delay)
            iterator = _seq()
        else:
            ex = ThreadPoolExecutor(max_workers=workers)
            iterator = as_completed([ex.submit(fetch, d) for d in pending])
        for fut in iterator:
            day, status, wheat, dated = fut.result()
            iso = day.isoformat()
            stats["requests"] += 1
            n += 1
            if status == "error":
                stats["errors"] += 1
            else:
                self.con.execute(
                    "INSERT OR REPLACE INTO amis_dates_checked (source_key, market_id, obs_date, http_status, has_data, checked_at) VALUES (?,?,?,?,?,?)",
                    (SOURCE_KEY, self.market_id, iso, 200, 1 if status == "has_data" else 0, pkt_now_iso()),
                )
            if status == "has_data" and self.store_quote(iso, wheat):
                stats["added"] += 1
                stats["has_data"] += 1
                with open(csv_path, "a", encoding="utf-8") as f:
                    f.write(f"{iso},{self.market_id},{wheat['min_price']},{wheat['max_price']},{wheat['modal_price']},{wheat['quantity']},{pkt_now_iso()}\n")
            elif status == "has_data":
                stats["has_data"] += 1
            if n % 2 == 0:
                self.con.commit()
            if n % 200 == 0:
                self.log.info("bulk market %s: %s/%s done, added=%s has_data=%s errors=%s",
                              self.market_id, n, len(pending), stats["added"], stats["has_data"], stats["errors"])
        self.con.execute(
            "UPDATE collection_runs SET finished_at=?, status=?, requests=?, rows_added=?, rows_skipped=?, errors=? WHERE id=?",
            (pkt_now_iso(), "completed", stats["requests"], stats["added"], stats["skipped"], stats["errors"], run_id),
        )
        self.con.commit()
        return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description="Collect official AMIS Punjab daily wheat prices")
    ap.add_argument("--market-id", type=int, default=16, help="AMIS market id (16=Layyah)")
    ap.add_argument("--start", default="2007-05-09")
    ap.add_argument("--end", default="today")
    ap.add_argument("--delay", type=float, default=0.25)
    ap.add_argument("--workers", type=int, default=1, help="Parallel fetch workers (bulk history mode)")
    ap.add_argument("--reverse", action="store_true", help="Fetch newest dates first")
    args = ap.parse_args(argv)
    end = date.today() if args.end == "today" else date.fromisoformat(args.end)
    start = date.fromisoformat(args.start)
    con = db.init_db()
    log = setup_logger("amis_collector", "collection.log")
    collector = AmisCollector(con, market_id=args.market_id, delay=args.delay, logger=log)
    collector.reverse = args.reverse
    stats = collector.collect_threaded(start, end, workers=max(1, args.workers))
    log.info("DONE market %s: %s", args.market_id, stats)
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
