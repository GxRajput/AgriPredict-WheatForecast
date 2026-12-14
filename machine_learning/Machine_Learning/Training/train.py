"""Model research, validation, selection and final test evaluation.

Many regression families are trained and compared on the same data:
  Baselines : naive last price, median historical ratio
  Linear    : Linear Regression, Ridge, Lasso, Elastic Net, Bayesian Ridge, ARD,
              Huber, SGD, Partial Least Squares
  Kernel    : SVR (RBF), Kernel Ridge, Gaussian Process
  Neighbours: K-Nearest Neighbours
  Trees     : Decision Tree, Random Forest, Extra Trees, Bagging, AdaBoost,
              Gradient Boosting, Hist Gradient Boosting
  Neural    : MLP Regressor

Training targets are scale-free price ratios (future genuine observed price /
current price). Every candidate is tuned and scored on the chronological
validation block. The best model per horizon (lowest validation MAE) is used for
production; the top three models per horizon are saved for the dashboard
comparison. The untouched test block is scored once for reporting.

The final production model is refit on every labelled observation available at
training time, including the newest market quotes, so each daily update teaches
the model the newest price.

Run:
    .venv/Scripts/python.exe Machine_Learning/Training/train.py
"""
from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sklearn.model_selection import TimeSeriesSplit

from Shared import db
from Shared.config import (EVAL_DIR, METADATA, MODELS, PRODUCTION, RANDOM_SEED, REPORTS, rel)
from Shared.modeling import (MODEL_LABELS, clip_ratio, fit_candidate, geometric_path, load_feature_dataset,
                             load_split_metadata, make_X, metrics, predict_ratio_batch, save_artifact)
from Shared.utils import pkt_now, pkt_now_iso, setup_logger, write_json

np.random.seed(RANDOM_SEED)
LOG = setup_logger("train", "training.log")
HORIZONS = {"h7": 7, "h30": 30}
TOL = {"h7": 5, "h30": 7}


def _split_rows(feats: pd.DataFrame, meta: dict):
    train = feats[(feats["obs_date"] >= meta["train"]["start"]) & (feats["obs_date"] <= meta["train"]["end"])].copy()
    valid = feats[(feats["obs_date"] >= meta["validation"]["start"]) & (feats["obs_date"] <= meta["validation"]["end"])].copy()
    test = feats[(feats["obs_date"] >= meta["test"]["start"]) & (feats["obs_date"] <= meta["test"]["end"])].copy()
    return train, valid, test


def _eligible(rows: pd.DataFrame, end_date: str, hname: str) -> pd.DataFrame:
    """Training rows only: keep rows with a real label whose target window ends inside the split."""
    h = HORIZONS[hname]
    limit = pd.Timestamp(end_date) - pd.Timedelta(days=h + TOL[hname])
    return rows[(rows["obs_date"] <= limit) & rows[f"y_{hname}"].notna()].copy()


def _test_rows(rows: pd.DataFrame, hname: str) -> pd.DataFrame:
    return rows[rows[f"y_{hname}"].notna()].copy()


def candidate_grids() -> list[tuple[str, list[dict]]]:
    """Every candidate model family and the small parameter grid tried for it."""
    return [
        ("ridge", [{"alpha": a} for a in (0.3, 1.0, 3.0, 10.0, 30.0, 100.0)]),
        ("lasso", [{"alpha": a} for a in (0.0003, 0.001, 0.003, 0.01)]),
        ("elastic_net", [{"alpha": a, "l1_ratio": r} for a in (0.001, 0.01) for r in (0.3, 0.7)]),
        ("bayesian_ridge", [{}]),
        ("ard", [{}]),
        ("linear_regression", [{}]),
        ("huber", [{"alpha": a} for a in (0.001, 0.01, 0.1)]),
        ("sgd", [{"alpha": a} for a in (0.0001, 0.001, 0.01)]),
        ("pls", [{"n_components": k} for k in (1, 2, 3)]),
        ("svr", [{"C": c, "epsilon": e} for c in (0.1, 1.0, 10.0) for e in (0.01,)]),
        ("kernel_ridge", [{"alpha": a, "kernel": k} for a in (0.1, 1.0, 10.0) for k in ("rbf", "linear")]),
        ("gaussian_process", [{}]),
        ("knn", [{"n_neighbors": k} for k in (3, 5, 9, 15)]),
        ("decision_tree", [{"max_depth": d, "min_samples_leaf": 4} for d in (3, 5, None)]),
        ("random_forest", [{"n_estimators": 300, "max_depth": d, "min_samples_leaf": 2} for d in (None, 8)]),
        ("extra_trees", [{"n_estimators": 300, "max_depth": d, "min_samples_leaf": 2} for d in (None, 8)]),
        ("bagging", [{"n_estimators": 200, "max_samples": m} for m in (0.7, 1.0)]),
        ("adaboost", [{"n_estimators": n, "learning_rate": 0.1} for n in (50, 200)]),
        ("gradient_boosting", [{"n_estimators": n, "learning_rate": 0.05, "max_depth": d}
                               for n in (100, 300) for d in (2, 3)]),
        ("hist_gradient_boosting", [
            {"max_iter": 300, "learning_rate": 0.05, "max_depth": 4, "l2_regularization": 1.0},
            {"max_iter": 500, "learning_rate": 0.03, "max_depth": 3, "l2_regularization": 1.0},
            {"max_iter": 300, "learning_rate": 0.05, "max_depth": 6, "l2_regularization": 2.0},
        ]),
        ("mlp", [{"hidden_layer_sizes": (32,), "alpha": a} for a in (0.01, 0.1, 1.0)]),
    ]


def _ratio_bounds(y: pd.Series) -> list[float]:
    y = y.astype(float)
    return [round(max(0.5, float(y.min()) * 0.98), 4), round(min(2.0, float(y.max()) * 1.02), 4)]


def _price_pred(model_name: str, model, rows: pd.DataFrame, bounds: list[float] | None = None) -> np.ndarray:
    cur = rows["price_40kg"].astype(float).values
    if model_name == "naive_last_price":
        return cur
    if model_name == "median_ratio":
        return cur * float(model["median_ratio"])
    ratio = predict_ratio_batch(model, make_X(rows))
    if bounds:
        ratio = np.clip(ratio, bounds[0], bounds[1])
    return cur * ratio


def _fit_selected(model_name: str, rows: pd.DataFrame, hname: str, tuned: dict):
    y = rows[f"y_{hname}_ratio"].astype(float)
    if model_name == "naive_last_price":
        return None
    if model_name == "median_ratio":
        return {"median_ratio": float(np.median(y))}
    params = tuned.get(model_name) or {}
    return fit_candidate(model_name, make_X(rows), y, params)


def _rolling_time_check(family: str, params: dict, rows: pd.DataFrame, hname: str, folds: int = 4) -> float | None:
    """Chronological rolling check inside train+validation rows (test block is never touched)."""
    rows = rows.sort_values("obs_date").reset_index(drop=True)
    y = rows[f"y_{hname}_ratio"].astype(float)
    X = make_X(rows)
    splitter = TimeSeriesSplit(n_splits=folds)
    maes = []
    for tr_idx, te_idx in splitter.split(X):
        if len(tr_idx) < 30 or len(te_idx) < 3:
            continue
        try:
            if family == "naive_last_price":
                pred = rows.iloc[te_idx]["price_40kg"].astype(float).values
            elif family == "median_ratio":
                pred = rows.iloc[te_idx]["price_40kg"].astype(float).values * float(np.median(y.iloc[tr_idx]))
            else:
                b = _ratio_bounds(y.iloc[tr_idx])
                m = fit_candidate(family, X.iloc[tr_idx], y.iloc[tr_idx], params)
                pred = _price_pred(family, m, rows.iloc[te_idx], b)
            met = metrics(rows.iloc[te_idx][f"y_{hname}"], pred)
        except Exception as e:
            LOG.warning("time check %s %s failed: %s", hname, family, e)
            continue
        if met.get("MAE") is not None:
            maes.append(met["MAE"])
    return round(float(np.mean(maes)), 3) if maes else None


def build_validation(tr: pd.DataFrame, va: pd.DataFrame, meta: dict):
    results, tuned = {}, {}
    for hname in HORIZONS:
        r_tr = _eligible(tr, meta["train"]["end"], hname)
        r_va = _test_rows(va, hname)
        sel = pd.concat([r_tr, r_va], ignore_index=True).dropna(subset=[f"y_{hname}_ratio"])
        y_tr = r_tr[f"y_{hname}_ratio"].astype(float)
        bounds = _ratio_bounds(y_tr)
        res, best_params = {}, {}
        # baselines
        for base_name, base_model in (("naive_last_price", None), ("median_ratio", {"median_ratio": float(np.median(y_tr))})):
            met = metrics(r_va[f"y_{hname}"], _price_pred(base_name, base_model, r_va, bounds))
            cv = _rolling_time_check(base_name, base_model or {}, sel, hname)
            res[base_name] = {"metrics": met, "params": base_model or {}, "cv_MAE": cv}
            best_params[base_name] = base_model or {}
            LOG.info("compare %s %-24s val_MAE=%s timecheck_MAE=%s", hname, base_name, met.get("MAE"), cv)
        for family, grid in candidate_grids():
            best = None
            t0 = time.time()
            for params in grid:
                try:
                    model = fit_candidate(family, make_X(r_tr), y_tr, params)
                    met = metrics(r_va[f"y_{hname}"], _price_pred(family, model, r_va, bounds))
                except Exception as e:  # keep the comparison running if one candidate fails
                    LOG.warning("candidate %s %s failed: %s", hname, family, e)
                    continue
                if best is None or met["MAE"] < best["metrics"]["MAE"]:
                    best = {"metrics": met, "params": params}
            if best is None:
                continue
            best["cv_MAE"] = _rolling_time_check(family, best["params"], sel, hname)
            res[family] = best
            best_params[family] = best["params"]
            LOG.info("compare %s %-24s val_MAE=%7.3f timecheck_MAE=%s (%.2fs)", hname, family,
                     best["metrics"]["MAE"], best["cv_MAE"], time.time() - t0)
        results[hname] = {k: {"MAE": v["metrics"].get("MAE"), "cv_MAE": v.get("cv_MAE"), "n": v["metrics"].get("n"),
                             "params": v.get("params", {})} for k, v in res.items()}
        tuned[hname] = {"results": res, "params": best_params, "bounds": bounds}
    return results, tuned


def selection_score(v: dict) -> float:
    score = v.get("cv_MAE")
    if score is None:
        score = v.get("MAE")
    return float(score) if score is not None else float("inf")


def select_winners(results: dict, n_top: int = 3) -> dict:
    winners = {}
    for hname in HORIZONS:
        # Baselines are benchmarks only; the production model is always a trained ML model.
        cand = {k: v for k, v in results[hname].items()
                if k not in ("naive_last_price", "median_ratio") and selection_score(v) < float("inf") and v.get("n", 0) > 0}
        ordered = sorted(cand.items(), key=lambda kv: selection_score(kv[1]))
        best = ordered[0][0]
        winners[hname] = {
            "model": best, "validation_MAE": cand[best]["MAE"], "cv_MAE": cand[best].get("cv_MAE"),
            "validation_n": cand[best]["n"],
            "candidates": cand,
            "top3": [{"rank": i + 1, "model": k, "label": MODEL_LABELS.get(k, k), "cv_MAE": v.get("cv_MAE"),
                      "validation_MAE": v["MAE"], "params": v.get("params", {})}
                     for i, (k, v) in enumerate(ordered[:n_top])],
        }
    return winners


def _fit_final(model_name: str, feats: pd.DataFrame, hname: str, params: dict):
    rows = feats[feats[f"y_{hname}_ratio"].notna()].copy()
    y = rows[f"y_{hname}_ratio"].astype(float)
    if model_name == "naive_last_price":
        return None, rows, {}
    if model_name == "median_ratio":
        p = {"median_ratio": float(np.median(y))}
        return p, rows, p
    model = fit_candidate(model_name, make_X(rows), y, params)
    return model, rows, params


def run_training(log=None) -> dict:
    log = log or LOG
    for d in (EVAL_DIR / "Metrics", EVAL_DIR / "Comparison", EVAL_DIR / "Backtesting", EVAL_DIR / "Residual_Analysis",
              EVAL_DIR / "Graphs", EVAL_DIR / "Seven_Days", EVAL_DIR / "Thirty_Days", REPORTS / "Models", PRODUCTION):
        d.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    feats = load_feature_dataset()
    meta = load_split_metadata()
    train, valid, test = _split_rows(feats, meta)
    log.info("feature rows=%s train=%s validation=%s test=%s", len(feats), len(train), len(valid), len(test))

    val_results, tuned = build_validation(train, valid, meta)
    winners = select_winners(val_results)
    log.info("winners (locked before test): %s", {k: v["model"] for k, v in winners.items()})

    artifacts, test_metrics, comparison = {}, {}, {}
    for hname in HORIZONS:
        win = winners[hname]["model"]
        r_tr = _eligible(train, meta["train"]["end"], hname)
        r_va = _test_rows(valid, hname)
        r_te = _test_rows(test, hname)
        bounds = tuned[hname]["bounds"]
        params = tuned[hname]["params"].get(win, {})

        # Honest test evaluation: candidate params tuned on train/validation only,
        # evaluation model refit on train+validation rows (test rows never seen).
        sel_rows = pd.concat([r_tr, r_va], ignore_index=True).dropna(subset=[f"y_{hname}_ratio"])
        sel_bounds = _ratio_bounds(sel_rows[f"y_{hname}_ratio"])
        val_model = fit_candidate(win, make_X(sel_rows), sel_rows[f"y_{hname}_ratio"].astype(float), params) \
            if win not in ("naive_last_price", "median_ratio") else _fit_selected(win, r_tr, hname, tuned[hname]["params"])
        pred_va = _price_pred(win, _fit_selected(win, r_tr, hname, tuned[hname]["params"]), r_va, bounds)
        sigma = float(np.std(r_va[f"y_{hname}"].values - pred_va)) if len(r_va) else float(0.02 * train["price_40kg"].median())
        pred_te = _price_pred(win, val_model, r_te, sel_bounds)
        test_metrics[hname] = metrics(r_te[f"y_{hname}"], pred_te)
        test_predictions = pd.DataFrame({"obs_date": r_te["obs_date"].values, "y_true": r_te[f"y_{hname}"].values, "y_pred": pred_te})

        # Full comparison on the same test rows (reporting only)
        comp = {
            "naive_last_price": metrics(r_te[f"y_{hname}"], _price_pred("naive_last_price", None, r_te)),
            "median_ratio": metrics(r_te[f"y_{hname}"], _price_pred("median_ratio", {"median_ratio": float(np.median(r_tr[f"y_{hname}_ratio"]))}, r_te)),
        }
        for family in val_results[hname]:
            if family in ("naive_last_price", "median_ratio"):
                continue
            try:
                mval = fit_candidate(family, make_X(sel_rows), sel_rows[f"y_{hname}_ratio"].astype(float), tuned[hname]["params"][family])
                comp[family] = metrics(r_te[f"y_{hname}"], _price_pred(family, mval, r_te, sel_bounds))
            except Exception as e:
                log.warning("test comparison %s %s failed: %s", hname, family, e)
        comparison[hname] = comp
        log.info("TEST %s winner=%s -> %s", hname, win, test_metrics[hname])

        # Final production model: refit on every labelled observation available now
        prod_model, prod_rows, prod_params = _fit_final(win, feats, hname, params)
        prod_bounds = _ratio_bounds(prod_rows[f"y_{hname}_ratio"])
        path = PRODUCTION / f"{win}_{hname}.joblib"
        if prod_model is not None:
            save_artifact(prod_model, path)
            sub = {"ridge": "Model_01", "hist_gradient_boosting": "Model_02", "extra_trees": "Model_03"}.get(win)
            if sub:
                save_artifact(prod_model, MODELS / sub / f"{win}_{hname}.joblib")
            path_rel = rel(path)
        else:
            path_rel = None

        # Top drivers (permutation importance on the validation block) for the dashboard factors
        top_features = []
        try:
            if prod_model is not None and len(r_va) >= 5:
                from sklearn.inspection import permutation_importance
                Xv = make_X(r_va)
                yv = r_va[f"y_{hname}_ratio"].astype(float)
                imp = permutation_importance(val_model, Xv, yv, n_repeats=5, random_state=42,
                                             scoring="neg_mean_absolute_error")
                order = np.argsort(-np.abs(imp.importances_mean))[:8]
                top_features = [str(Xv.columns[i]) for i in order]
        except Exception as e:
            log.warning("permutation importance failed %s: %s", hname, e)
        if not top_features:
            top_features = ["momentum_5", "price_vs_mean_5", "obs_lag_1", "roll_ret_std_5", "is_rabi_sowing"]

        artifacts[hname] = {
            "model": win, "label": MODEL_LABELS.get(win, win), "horizon": HORIZONS[hname],
            "path": path_rel, "params": prod_params, "sigma": round(sigma, 2),
            "ratio_bounds": prod_bounds, "top_features": top_features,
            "validation_MAE": winners[hname]["validation_MAE"],
            "test_MAE": test_metrics[hname].get("MAE"),
        }
        if len(test_predictions):
            folder = "Seven_Days" if hname == "h7" else "Thirty_Days"
            test_predictions.to_csv(EVAL_DIR / folder / f"test_predictions_{hname}.csv", index=False)

    # Remove stale model files from older training runs so only active artifacts stay.
    keep_names = {Path(a["path"]).name for a in artifacts.values() if a.get("path")}
    for old in PRODUCTION.glob("*.joblib"):
        if old.name not in keep_names:
            old.unlink()

    latest_row = feats.sort_values("obs_date").iloc[-1]
    feature_medians = {c: round(float(feats[c].astype(float).median()), 6) for c in json.loads(
        (METADATA / "feature_metadata.json").read_text(encoding="utf-8"))["features"]}

    validation_comparison = {}
    for hname in HORIZONS:
        validation_comparison[hname] = {
            k: {"label": MODEL_LABELS.get(k, k), "validation_MAE": v["MAE"], "cv_MAE": v.get("cv_MAE"),
                "test_MAE": (comparison[hname].get(k) or {}).get("MAE")}
            for k, v in val_results[hname].items()
        }

    write_json(EVAL_DIR / "Metrics" / "validation_results.json", val_results)
    write_json(EVAL_DIR / "Metrics" / "test_metrics.json", test_metrics)
    write_json(EVAL_DIR / "Metrics" / "comparison_table.json", comparison)
    rows = []
    for hname in HORIZONS:
        for model_name, m in comparison[hname].items():
            if m and m.get("n"):
                rows.append({"horizon": hname, "model": model_name,
                             "validation_MAE": val_results[hname].get(model_name, {}).get("MAE"),
                             **{k: m.get(k) for k in ("n", "MAE", "RMSE", "MAPE_pct", "sMAPE_pct", "WAPE_pct",
                                                      "Directional_Accuracy_pct", "Mean_Forecast_Bias")}})
    pd.DataFrame(rows).to_csv(EVAL_DIR / "Comparison" / "model_comparison_test.csv", index=False)

    version = f"model-{pkt_now().strftime('%Y%m%d-%H%M%S')}"
    n_models = len(set(val_results["h7"]) | set(val_results["h30"]))
    prod_cfg = {
        "version": version, "generated_at": pkt_now_iso(),
        "target": "Layyah Mandi wheat wholesale modal price (PKR per 40 kg)",
        "selection_rule": "lowest rolling time-check MAE (4 chronological folds inside train+validation) per horizon among trained ML models; baselines are benchmarks only; top 3 models kept for comparison; test block is never used for selection",
        "target_transform": "price ratio = future genuine observed price / current price; forecast price = current price x predicted ratio",
        "n_models_tested": n_models,
        "validation_candidates": val_results, "winners": winners,
        "handling": {k: v["model"] for k, v in winners.items()},
        "artifacts": {h: {k: a[k] for k in ("model", "label", "path", "params", "sigma", "ratio_bounds", "validation_MAE", "test_MAE")}
                      for h, a in artifacts.items()},
        "interval_sigma": {h: a["sigma"] for h, a in artifacts.items()},
        "test_metrics": test_metrics, "comparison_test": comparison,
        "validation_comparison": validation_comparison,
        "top_models": {hname: winners[hname]["top3"] for hname in HORIZONS},
        "features": json.loads((METADATA / "feature_metadata.json").read_text(encoding="utf-8"))["features"],
        "split": meta, "training_duration_sec": round(time.time() - t0, 1),
    }
    write_json(PRODUCTION / "production_config.json", prod_cfg)
    write_json(PRODUCTION / "active_model.json", {
        "version": version,
        "model_7": {"model": artifacts["h7"]["model"], "label": artifacts["h7"]["label"],
                    "artifact": artifacts["h7"]["path"], "sigma": artifacts["h7"]["sigma"],
                    "validation_MAE": winners["h7"]["validation_MAE"], "cv_MAE": winners["h7"]["cv_MAE"],
                    "params": artifacts["h7"]["params"], "ratio_bounds": artifacts["h7"]["ratio_bounds"]},
        "model_30": {"model": artifacts["h30"]["model"], "label": artifacts["h30"]["label"],
                     "artifact": artifacts["h30"]["path"], "sigma": artifacts["h30"]["sigma"],
                     "validation_MAE": winners["h30"]["validation_MAE"], "cv_MAE": winners["h30"]["cv_MAE"],
                     "params": artifacts["h30"]["params"], "ratio_bounds": artifacts["h30"]["ratio_bounds"]},
        "top3": {hname: winners[hname]["top3"] for hname in HORIZONS},
        "features": prod_cfg["features"],
        "feature_medians": feature_medians,
        "top_features": {h: artifacts[h]["top_features"] for h in HORIZONS},
        "trained_at": pkt_now_iso(),
        "trained_through": str(latest_row["obs_date"].date()),
        "train_period": {"start": meta["train"]["start"], "end": meta["validation"]["end"]},
        "test_period": meta["test"],
        "target_transform": "ratio",
    })
    write_json(METADATA / "production_model_card.json", {
        "selected_models": {h: winners[h]["model"] for h in HORIZONS},
        "selected_labels": {h: MODEL_LABELS.get(winners[h]["model"], winners[h]["model"]) for h in HORIZONS},
        "trained_at": pkt_now_iso(),
        "data_through": str(latest_row["obs_date"].date()),
        "training_period": {"start": meta["train"]["start"], "end": meta["validation"]["end"]},
        "test_period": meta["test"],
        "features": prod_cfg["features"],
        "test_metrics": test_metrics,
        "top_models": prod_cfg["top_models"],
        "validation_comparison": validation_comparison,
        "n_models_tested": n_models,
        "known_limitations": [
            "Layyah wheat quotes are reported on market days only, so the series has gaps.",
            "The test block is small (about 15 quotes), so test scores are rough.",
            "Price shocks from policy, weather or supply are not in the data and cannot be predicted.",
        ],
    })

    con = db.init_db()
    con.execute("UPDATE model_versions SET is_production=0 WHERE is_production=1")
    for hname, a in artifacts.items():
        con.execute(
            """INSERT OR REPLACE INTO model_versions (version, model_name, family, horizon, path, trained_at, train_start, train_end,
               features_json, metrics_json, is_production, status, notes) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (f"{version}_{hname}", f"{a['model']} ({hname})", a["model"], HORIZONS[hname], a["path"] or "", pkt_now_iso(),
             meta["train"]["start"], meta["validation"]["end"], json.dumps(prod_cfg["features"]),
             json.dumps(test_metrics.get(hname, {})), 1, "production",
             f"Selected by validation MAE={winners[hname]['validation_MAE']}"),
        )
    con.execute("INSERT INTO training_experiments (run_at, model_family, horizon, config_json, metrics_json, status, duration_sec) VALUES (?,?,?,?,?,?,?)",
                (pkt_now_iso(), "full_pipeline", None, json.dumps({"n_models": n_models, "top3": prod_cfg["top_models"]}),
                 json.dumps(test_metrics), "completed", round(time.time() - t0, 1)))
    con.commit(); con.close()
    log.info("training complete in %.1fs: winners=%s", time.time() - t0, {k: v["model"] for k, v in winners.items()})
    return {"version": version, "winners": {k: v["model"] for k, v in winners.items()},
            "top3": prod_cfg["top_models"], "test_metrics": test_metrics, "n_models": n_models,
            "duration_sec": round(time.time() - t0, 1)}


if __name__ == "__main__":
    print(json.dumps(run_training(), indent=2, default=str))
