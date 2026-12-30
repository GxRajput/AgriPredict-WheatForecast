"""Automation and monitoring tests on isolated synthetic fixtures (never used for real forecasts)."""
from pathlib import Path

from Shared import db
from Shared.utils import pkt_now_iso
from Machine_Learning.Monitoring import monitor


def _temp_db(tmp_path: Path):
    p = tmp_path / "auto.db"
    con = db.init_db(p)
    return p, con


def _patch_db(monkeypatch, p: Path):
    orig_init, orig_connect = db.init_db, db.connect
    monkeypatch.setattr(monitor.db, "init_db", lambda *a, **k: orig_init(p))
    monkeypatch.setattr(monitor.db, "connect", lambda *a, **k: orig_connect(p))


def test_forecast_actual_reconciliation(tmp_path, monkeypatch):
    p, con = _temp_db(tmp_path)
    now = "2026-01-03T10:00:00+05:00"
    con.execute("INSERT INTO daily_observations (obs_date, market_id, commodity_id, price_40kg, source_key, verification_status) VALUES (?,?,?,?,?,?)",
                ("2026-01-10", 16, 1, 4000.0, "amis_punjab_web", "verified_single_source"))
    cur = con.execute("INSERT INTO forecast_runs (run_at, horizon, model_version, latest_actual_date, latest_actual_price, status) VALUES (?,?,?,?,?,?)",
                      (now, 7, "vtest", "2026-01-03", 3950.0, "OK"))
    run_id = cur.lastrowid
    con.execute("INSERT INTO forecast_values (run_id, target_date, lead_day, predicted_price) VALUES (?,?,?,?)", (run_id, "2026-01-10", 7, 4050.0))
    con.commit(); con.close()
    _patch_db(monkeypatch, p)
    res = monitor.evaluate_actuals()
    assert res["matched"] == 1
    con = db.connect(p)
    row = con.execute("SELECT actual_price, abs_error FROM actual_vs_predicted").fetchone()
    assert row["actual_price"] == 4000.0 and round(row["abs_error"], 2) == 50.0
    con.close()


def test_retrain_decision_no_data(tmp_path, monkeypatch):
    p, con = _temp_db(tmp_path)
    con.commit(); con.close()
    _patch_db(monkeypatch, p)
    d = monitor.drift_analysis()
    assert d["status"] == "no_data"


def test_metrics_empty_db(tmp_path, monkeypatch):
    p, con = _temp_db(tmp_path)
    con.commit(); con.close()
    _patch_db(monkeypatch, p)
    out = monitor.compute_metrics()
    assert out["n_evaluated"] == 0
