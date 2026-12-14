"""Consolidated evaluation report from saved training/evaluation metrics."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from Shared.config import EVAL_DIR, PRODUCTION, REPORTS


def main() -> int:
    metrics_dir = EVAL_DIR / "Metrics"
    required = ["validation_results.json", "test_metrics.json", "comparison_table.json", "path_metrics.json"]
    missing = [f for f in required if not (metrics_dir / f).exists()]
    if missing:
        print("Missing evaluation files:", missing, "- run training first.")
        return 1
    val = json.loads((metrics_dir / "validation_results.json").read_text(encoding="utf-8"))
    test = json.loads((metrics_dir / "test_metrics.json").read_text(encoding="utf-8"))
    comp = json.loads((metrics_dir / "comparison_table.json").read_text(encoding="utf-8"))
    path = json.loads((metrics_dir / "path_metrics.json").read_text(encoding="utf-8"))
    active = json.loads((PRODUCTION / "active_model.json").read_text(encoding="utf-8"))
    lines = ["# Model Evaluation Report", "", "Target: Layyah Mandi wheat wholesale modal price (PKR per 40 kg).",
             "All test numbers use the untouched final test period.", "", "## Selected production models", ""]
    for h in ("h7", "h30"):
        key = "model_7" if h == "h7" else "model_30"
        lines.append(f"- Horizon {active[key]['horizon'] if 'horizon' in active[key] else ('7' if h=='h7' else '30')} days: **{active[key]['model']}** (validation MAE {active[key]['validation_MAE']})")
    lines += ["", "## Validation comparison (MAE, PKR per 40 kg)", ""]
    for hname in ("h7", "h30"):
        lines.append(f"### {hname}")
        for model, m in val[hname].items():
            lines.append(f"- {model}: MAE={m.get('MAE')}, n={m.get('n')}")
        lines.append("")
    lines += ["## Untouched test period", ""]
    for hname in ("h7", "h30"):
        m = test.get(hname, {})
        lines.append(f"### {hname}: MAE={m.get('MAE')}, RMSE={m.get('RMSE')}, MAPE={m.get('MAPE_pct')}%, WAPE={m.get('WAPE_pct')}%, Directional accuracy={m.get('Directional_Accuracy_pct')}%, n={m.get('n')}")
    lines += ["", "## Test comparison across all candidates", ""]
    rows = []
    for hname in ("h7", "h30"):
        for model, m in (comp.get(hname) or {}).items():
            if m:
                rows.append({"horizon": hname, "model": model, **{k: m.get(k) for k in ("n", "MAE", "RMSE", "MAPE_pct", "sMAPE_pct", "WAPE_pct", "Directional_Accuracy_pct", "Mean_Forecast_Bias")}})
    df = pd.DataFrame(rows)
    if not df.empty:
        cols = list(df.columns)
        lines.append("| " + " | ".join(cols) + " |")
        lines.append("|" + "|".join(["---"] * len(cols)) + "|")
        for _, r in df.iterrows():
            lines.append("| " + " | ".join("" if pd.isna(r[c]) else str(r[c]) for c in cols) + " |")
    lines += ["", "## Forecast path evaluation (selected production models, test origins)", "", "```json", json.dumps(path, indent=2), "```",
              "", "Note: forecasts are direct ratio models (future price / current price) evaluated at every test origin.",
              "SARIMAX was screened out: official AMIS Layyah reporting is too sparse and irregular for a stable continuous daily statistical model.",
              "Validation and test sets contain only genuine verified observations, so sample sizes are small and are reported with every metric."]
    out = REPORTS / "Models" / "evaluation_report.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Evaluation report written:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
