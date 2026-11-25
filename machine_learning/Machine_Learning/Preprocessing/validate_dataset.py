"""Dataset validation: checks the processed verified dataset and split boundaries."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from Shared.config import METADATA, PROCESSED, REPORTS
from Shared.utils import pkt_now_iso


def main() -> int:
    path = PROCESSED / "layyah_wheat_daily_valid.csv"
    if not path.exists():
        print("Processed dataset missing. Run preprocessing first.")
        return 1
    df = pd.read_csv(path, parse_dates=["obs_date"])
    checks = {
        "rows": int(len(df)),
        "unique_dates": bool(not df["obs_date"].duplicated().any()),
        "sorted_by_date": bool(df["obs_date"].is_monotonic_increasing),
        "prices_positive": bool((df["price_40kg"] > 0).all()),
        "min_le_modal_le_max": bool(((df["min_40kg"] <= df["price_40kg"] + 0.01) & (df["price_40kg"] <= df["max_40kg"] + 0.01)).all()),
        "no_missing_price": bool(df["price_40kg"].notna().all()),
        "unit_matches_target": bool((df["unit_original"] == "PKR per 100 kg").all()),
        "coverage_start": str(df["obs_date"].min().date()),
        "coverage_end": str(df["obs_date"].max().date()),
    }
    split_path = METADATA / "split_metadata.json"
    if split_path.exists():
        split = json.loads(split_path.read_text(encoding="utf-8"))
        t_end = pd.Timestamp(split["train"]["end"])
        v_start = pd.Timestamp(split["validation"]["start"])
        v_end = pd.Timestamp(split["validation"]["end"])
        t_start = pd.Timestamp(split["test"]["start"])
        checks["chronological_split"] = bool(t_end < v_start and v_end < t_start)
        checks["embargo_days_train_valid"] = int((v_start - t_end).days)
        checks["embargo_days_valid_test"] = int((t_start - v_end).days)
        checks["split_has_observations"] = bool(split["train"]["observed"] > 0 and split["validation"]["observed"] > 0 and split["test"]["observed"] > 0)
    checks["all_passed"] = all(v for k, v in checks.items() if isinstance(v, bool))
    checks["checked_at"] = pkt_now_iso()
    (REPORTS / "Data" / "dataset_validation.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
    lines = ["# Dataset Validation Report", "", f"Checked: {checks['checked_at']}", ""]
    for k, v in checks.items():
        if isinstance(v, bool):
            lines.append(f"- {k}: {'PASS' if v else 'FAIL'}")
    lines += ["", f"Rows: {checks['rows']}", f"Coverage: {checks['coverage_start']} to {checks['coverage_end']}"]
    (REPORTS / "Data" / "dataset_validation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(checks, indent=2))
    return 0 if checks["all_passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
