"""Database tests with temporary SQLite files."""
from pathlib import Path

from Shared import db


def _raw(date_str, modal, market=16):
    return {"source_key": "amis_punjab_web", "market_id": market, "commodity_id": 1, "obs_date": date_str,
            "min_price": modal - 100, "max_price": modal + 100, "modal_price": modal, "quantity": None,
            "unit_original": "PKR per 100 kg", "raw_json": "{}", "payload_hash": "h", "collected_at": "2026-01-01"}


def _obs(date_str, price, market=16):
    return {"obs_date": date_str, "market_id": market, "commodity_id": 1, "min_40kg": price - 10,
            "max_40kg": price + 10, "price_40kg": price, "quantity": None, "unit_original": "PKR per 100 kg",
            "source_key": "amis_punjab_web"}


def test_init_and_duplicate_prevention(tmp_path):
    p = tmp_path / "t.db"
    con = db.init_db(p)
    assert db.insert_raw_quote(con, _raw("2019-05-02", 2900)) is True
    assert db.insert_raw_quote(con, _raw("2019-05-02", 2900)) is False
    con.commit()
    assert con.execute("SELECT COUNT(*) FROM raw_quotes").fetchone()[0] == 1
    assert con.execute("SELECT COUNT(*) FROM markets WHERE id=16").fetchone()[0] == 1
    con.close()


def test_observation_insert_revise_unchanged(tmp_path):
    p = tmp_path / "t.db"
    con = db.init_db(p)
    assert db.upsert_daily_observation(con, _obs("2019-05-02", 1160)) == "inserted"
    assert db.upsert_daily_observation(con, _obs("2019-05-02", 1160)) == "unchanged"
    assert db.upsert_daily_observation(con, _obs("2019-05-02", 1175)) == "revised"
    con.commit()
    row = con.execute("SELECT price_40kg, revision FROM daily_observations WHERE obs_date='2019-05-02'").fetchone()
    assert row["price_40kg"] == 1175 and row["revision"] == 1
    corr = con.execute("SELECT COUNT(*) FROM historical_corrections").fetchone()[0]
    assert corr == 1
    con.close()


def test_backup_restore_integrity(tmp_path):
    p = tmp_path / "src.db"
    con = db.init_db(p)
    db.upsert_daily_observation(con, _obs("2019-05-02", 1160))
    con.commit(); con.close()
    b = db.backup_db(p, tmp_path / "backup.db")
    chk = db.check_integrity(b)
    assert chk["integrity"] == "ok"
    assert chk["tables"]["daily_observations"] == 1
    target = tmp_path / "restored.db"
    db.restore_db(b, target)
    assert db.check_integrity(target)["tables"]["daily_observations"] == 1


def test_parameterized_query_is_safe(tmp_path):
    p = tmp_path / "t.db"
    con = db.init_db(p)
    db.upsert_daily_observation(con, _obs("2019-05-02", 1160))
    con.commit()
    row = con.execute("SELECT price_40kg FROM daily_observations WHERE obs_date=? AND market_id=?", ("2019-05-02'; DROP TABLE daily_observations;--", 16)).fetchone()
    assert row is None
    assert con.execute("SELECT COUNT(*) FROM daily_observations").fetchone()[0] == 1
    con.close()
