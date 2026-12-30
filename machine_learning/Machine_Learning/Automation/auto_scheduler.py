"""Background daily auto-update: fetch the newest Layyah wheat quotes, save them,
retrain the models when a new price arrives, and refresh the 7/30-day forecasts.

Controlled by the environment variable AGRIPREDICT_AUTO_UPDATE=1. When it is not
set (for example in tests or on a read-only host) nothing runs in the background.
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

from Shared.config import REPORTS
from Shared.utils import pkt_now, pkt_now_iso, setup_logger, write_json

LOG = setup_logger("auto_scheduler", "automation.log")
_STATE = REPORTS / "Development" / "auto_update_state.json"
_START_LOCK = threading.Lock()
_STARTED = False


def auto_update_enabled() -> bool:
    return os.getenv("AGRIPREDICT_AUTO_UPDATE", "0").strip().lower() in ("1", "true", "yes", "on")


def _read_state() -> dict:
    try:
        return json.loads(_STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_state(state: dict) -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    _STATE.parent.mkdir(parents=True, exist_ok=True)
    write_json(_STATE, state)


def run_daily_update_once(force: bool = False) -> dict | None:
    """Run one update if it has not already completed today (Pakistan time)."""
    today = pkt_now().date().isoformat()
    state = _read_state()
    if not force and state.get("last_run_date") == today and state.get("status") == "completed":
        return None
    from Machine_Learning.Automation.daily_update import run_daily_update
    LOG.info("auto update starting for %s", today)
    res = run_daily_update()
    _write_state({"last_run_date": today, "last_run_at": pkt_now_iso(), "status": res.get("status"),
                  "new_data": res.get("new_data"),
                  "retrain": (res.get("steps") or {}).get("retrain", {}).get("status")})
    LOG.info("auto update finished: %s", res.get("status"))
    return res


def _loop(interval_sec: int, initial_delay_sec: int) -> None:
    time.sleep(initial_delay_sec)
    while True:
        try:
            run_daily_update_once()
        except Exception as e:
            LOG.exception("auto update failed: %s", e)
        time.sleep(interval_sec)


def start_auto_update(initial_delay_sec: int = 20, interval_sec: int = 6 * 3600):
    """Start the background daily update thread once (only when enabled)."""
    global _STARTED
    if not auto_update_enabled():
        return None
    with _START_LOCK:
        if _STARTED:
            return None
        _STARTED = True
    t = threading.Thread(target=_loop, args=(interval_sec, initial_delay_sec), daemon=True, name="agripredict-auto-update")
    t.start()
    LOG.info("auto update thread started (initial delay %ss, interval %ss)", initial_delay_sec, interval_sec)
    return t
