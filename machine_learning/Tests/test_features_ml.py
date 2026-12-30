"""Machine-learning unit tests: features, leakage, targets, metrics, inference guards."""
import numpy as np
import pandas as pd
import pytest

from Machine_Learning.Feature_Engineering.build_features import FEATURE_COLUMNS, build_observation_features
from Machine_Learning.Inference import predict as engine
from Shared.modeling import geometric_path, metrics, naive_scale


def _observations(n=120, start="2026-01-01", every=2):
    dates = pd.date_range(start, periods=n, freq="D")[::every]
    price = np.array([4000 + i * 10.0 for i in range(len(dates))])
    return pd.DataFrame({
        "obs_date": dates, "price_40kg": price, "min_40kg": price - 50, "max_40kg": price + 50,
        "quantity": np.full(len(dates), 100.0), "source_key": "test", "verification_status": "verified_single_source",
    })


def test_feature_dataset_columns_and_causality():
    obs = _observations()
    feats = build_observation_features(obs)
    assert set(FEATURE_COLUMNS).issubset(feats.columns)
    assert len(feats) == len(obs)
    # later rows must use only their own past: lag_1 of row i equals price[i-1] / price[i] - 1
    i = 10
    assert feats["obs_lag_1"].iloc[i] == pytest.approx(obs["price_40kg"].iloc[i - 1] / obs["price_40kg"].iloc[i] - 1)
    assert feats["obs_lag_1"].iloc[0] != feats["obs_lag_1"].iloc[1] or np.isnan(feats["obs_lag_1"].iloc[0])


def test_features_do_not_change_when_future_prices_change():
    obs = _observations()
    f1 = build_observation_features(obs)
    obs2 = obs.copy()
    obs2.loc[obs2.index >= 40, "price_40kg"] *= 3
    f2 = build_observation_features(obs2)
    cols = FEATURE_COLUMNS
    a = f1.iloc[:40][cols].fillna(-999).values
    b = f2.iloc[:40][cols].fillna(-999).values
    assert np.allclose(a, b)


def test_targets_are_genuine_future_observations_only():
    obs = _observations()
    feats = build_observation_features(obs)
    for i in range(5, 40):
        y = feats["y_h7"].iloc[i]
        if pd.notna(y):
            later = obs[obs["obs_date"] >= obs["obs_date"].iloc[i] + pd.Timedelta(days=7)]
            later = later[later["obs_date"] <= obs["obs_date"].iloc[i] + pd.Timedelta(days=12)]
            assert len(later) > 0
            assert y == pytest.approx(float(later["price_40kg"].iloc[0]))


def test_targets_never_invent_prices():
    obs = _observations(n=10)
    obs["price_40kg"] = np.nan
    feats = build_observation_features(obs)
    assert feats.empty or (feats["y_h7"].isna().all() and feats["y_h30"].isna().all())


def test_target_ratio_equals_price_over_current():
    feats = build_observation_features(_observations())
    row = feats.dropna(subset=["y_h7"]).iloc[0]
    assert row["y_h7_ratio"] == pytest.approx(row["y_h7"] / row["price_40kg"])


def test_metrics_basic():
    m = metrics([100, 200, 300], [110, 190, 330], y_train_naive_scale=10)
    assert m["MAE"] == pytest.approx(16.667, rel=1e-2)
    assert m["RMSE"] > 0 and m["MAPE_pct"] > 0
    assert "MASE" in m and m["n"] == 3
    assert metrics([], []) == {"n": 0}


def test_naive_scale():
    assert naive_scale([1, 2, 4, 8]) == pytest.approx((1 + 2 + 4) / 3)
    assert naive_scale([5]) == 0.0


def test_geometric_path_endpoints():
    path = geometric_path(4000, 4100, 4300)
    assert len(path) == 30
    assert path["predicted_price"].iloc[6] == pytest.approx(4100, rel=1e-3)
    assert path["predicted_price"].iloc[29] == pytest.approx(4300, rel=1e-3)
    assert path["predicted_price"].is_monotonic_increasing


def test_unsupported_horizon_raises():
    with pytest.raises(engine.ForecastError) as e:
        engine.generate_forecast(14)
    assert e.value.code == "UNSUPPORTED_HORIZON"


def test_missing_model_raises(monkeypatch):
    monkeypatch.setattr(engine, "_active_config", lambda: (_ for _ in ()).throw(engine.ForecastError("MODEL_NOT_AVAILABLE", "no model")))
    with pytest.raises(engine.ForecastError) as e:
        engine.generate_forecast(7)
    assert e.value.code == "MODEL_NOT_AVAILABLE"


def test_engine_status_structure():
    st = engine.engine_status()
    assert "database" in st and "observations" in st and "model" in st
