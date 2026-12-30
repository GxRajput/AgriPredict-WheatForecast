"""Generate a data snapshot report from the current project state."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from Shared import db
from Shared.config import REPORTS
from Shared.utils import pkt_now_iso


def collect_snapshot() -> dict:
    con = db.init_db()
    def one(sql, params=()):
        return con.execute(sql, params).fetchone()[0]
    snap = {
        "generated_at": pkt_now_iso(),
        "raw_quotes": one("SELECT COUNT(*) FROM raw_quotes"),
        "daily_observations_target": one("SELECT COUNT(*) FROM daily_observations WHERE market_id=16 AND commodity_id=1"),
        "flagged_target": one("SELECT COUNT(*) FROM daily_observations WHERE market_id=16 AND commodity_id=1 AND verification_status LIKE 'flagged%'"),
        "supporting_observations": one("SELECT COUNT(*) FROM daily_observations WHERE market_id<>16"),
        "dates_checked_target": one("SELECT COUNT(*) FROM amis_dates_checked WHERE market_id=16"),
        "monthly_rows": one("SELECT COUNT(*) FROM monthly_observations"),
        "data_quality_problems": one("SELECT COUNT(*) FROM data_quality_problems"),
        "forecast_runs": one("SELECT COUNT(*) FROM forecast_runs"),
        "models": one("SELECT COUNT(*) FROM model_versions"),
    }
    row = con.execute("SELECT MIN(obs_date), MAX(obs_date) FROM daily_observations WHERE market_id=16 AND verification_status NOT LIKE 'flagged%'").fetchone()
    snap["first_valid_observation"], snap["latest_valid_observation"] = row[0], row[1]
    con.close()
    for name, path in [("coverage", REPORTS / "Data" / "coverage_summary.json"),
                       ("sources", REPORTS / "Data" / "source_registry.json"),
                       ("dataset_validation", REPORTS / "Data" / "dataset_validation.json"),
                       ("test_metrics", ROOT / "Machine_Learning" / "Evaluation" / "Metrics" / "test_metrics.json"),
                       ("path_metrics", ROOT / "Machine_Learning" / "Evaluation" / "Metrics" / "path_metrics.json")]:
        if path.exists():
            snap[name] = json.loads(path.read_text(encoding="utf-8"))
    return snap


def main() -> int:
    snap = collect_snapshot()
    out = REPORTS / "Development" / "summary_snapshot.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(snap, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: v for k, v in snap.items() if not isinstance(v, (dict, list))}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
