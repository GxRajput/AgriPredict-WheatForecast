"""Shared modelling helpers: metrics, feature matrix, ratio models, artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (AdaBoostRegressor, BaggingRegressor, ExtraTreesRegressor, GradientBoostingRegressor,
                              HistGradientBoostingRegressor, RandomForestRegressor)
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.impute import SimpleImputer
from sklearn.kernel_ridge import KernelRidge
from sklearn.linear_model import (ARDRegression, BayesianRidge, ElasticNet, HuberRegressor, Lasso, LinearRegression,
                                  Ridge, SGDRegressor)
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import Pipeline
from sklearn.cross_decomposition import PLSRegression
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor

from Shared.config import METADATA, PROCESSED

FEATURE_COLUMNS: list[str] = []

# Readable names for every candidate model family (used by the dashboard).
MODEL_LABELS: dict[str, str] = {
    "naive_last_price": "Naive (last price stays flat)",
    "median_ratio": "Median historical change",
    "linear_regression": "Linear Regression",
    "ridge": "Ridge Regression",
    "lasso": "Lasso Regression",
    "elastic_net": "Elastic Net",
    "bayesian_ridge": "Bayesian Ridge",
    "ard": "Automatic Relevance Determination",
    "huber": "Huber Regressor (robust linear)",
    "sgd": "Stochastic Gradient Descent",
    "pls": "Partial Least Squares",
    "svr": "Support Vector Regression (RBF)",
    "kernel_ridge": "Kernel Ridge (RBF)",
    "gaussian_process": "Gaussian Process",
    "knn": "K-Nearest Neighbours",
    "decision_tree": "Decision Tree",
    "random_forest": "Random Forest",
    "extra_trees": "Extra Trees",
    "bagging": "Bagging Regressor",
    "adaboost": "AdaBoost",
    "gradient_boosting": "Gradient Boosting",
    "hist_gradient_boosting": "Hist Gradient Boosting",
    "mlp": "Neural Network (MLP)",
    "sarimax": "SARIMAX (time series)",
}


def feature_columns() -> list[str]:
    global FEATURE_COLUMNS
    if not FEATURE_COLUMNS:
        meta = json.loads((METADATA / "feature_metadata.json").read_text(encoding="utf-8"))
        FEATURE_COLUMNS = meta["features"]
    return FEATURE_COLUMNS


def load_feature_dataset() -> pd.DataFrame:
    df = pd.read_csv(PROCESSED / "layyah_wheat_features.csv", parse_dates=["obs_date"])
    return df


def load_split_metadata() -> dict:
    return json.loads((METADATA / "split_metadata.json").read_text(encoding="utf-8"))


def metrics(y_true, y_pred, y_train_naive_scale: float | None = None) -> dict:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float).ravel()
    mask = np.isfinite(y_true) & np.isfinite(y_pred)
    y_true, y_pred = y_true[mask], y_pred[mask]
    if len(y_true) == 0:
        return {"n": 0}
    err = y_pred - y_true
    abs_err = np.abs(err)
    mae = float(mean_absolute_error(y_true, y_pred))
    mse = float(mean_squared_error(y_true, y_pred))
    rmse = float(np.sqrt(mse))
    nonzero = y_true != 0
    mape = float(np.mean(abs_err[nonzero] / np.abs(y_true[nonzero])) * 100) if nonzero.any() else None
    denom = (np.abs(y_true) + np.abs(y_pred)) / 2.0
    smape = float(np.mean(np.where(denom > 0, abs_err / denom, 0.0)) * 100)
    wape = float(np.sum(abs_err) / np.sum(np.abs(y_true)) * 100) if np.sum(np.abs(y_true)) > 0 else None
    d_true = np.diff(y_true)
    d_pred = np.diff(y_pred)
    direction = float(np.mean(np.sign(d_true) == np.sign(d_pred)) * 100) if len(d_true) else None
    out = {
        "n": int(len(y_true)), "MAE": round(mae, 3), "MSE": round(mse, 3), "RMSE": round(rmse, 3),
        "MAPE_pct": round(mape, 3) if mape is not None else None,
        "sMAPE_pct": round(smape, 3), "WAPE_pct": round(wape, 3) if wape is not None else None,
        "R2": round(float(r2_score(y_true, y_pred)), 4) if len(y_true) > 2 else None,
        "Directional_Accuracy_pct": round(direction, 2) if direction is not None else None,
        "Mean_Forecast_Bias": round(float(np.mean(err)), 3),
    }
    if y_train_naive_scale and y_train_naive_scale > 0:
        out["MASE"] = round(mae / y_train_naive_scale, 4)
    return out


def naive_scale(series: np.ndarray) -> float:
    d = np.diff(np.asarray(series, dtype=float))
    d = d[np.isfinite(d)]
    return float(np.mean(np.abs(d))) if len(d) else 0.0


def make_X(df: pd.DataFrame) -> pd.DataFrame:
    return df[feature_columns()].astype(float)


def _pipeline(estimator, scale: bool) -> Pipeline:
    steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale:
        steps.append(("scaler", StandardScaler()))
    steps.append(("model", estimator))
    return Pipeline(steps)


def fit_candidate(family: str, X: pd.DataFrame, y: pd.Series, params: dict | None = None) -> Pipeline:
    """Build and fit one candidate regressor family on a price-ratio target."""
    p = dict(params or {})
    if family == "ridge":
        return _pipeline(Ridge(alpha=float(p.get("alpha", 10.0))), True).fit(X, y)
    if family == "lasso":
        return _pipeline(Lasso(alpha=float(p.get("alpha", 0.001)), max_iter=20000), True).fit(X, y)
    if family == "elastic_net":
        return _pipeline(ElasticNet(alpha=float(p.get("alpha", 0.01)), l1_ratio=float(p.get("l1_ratio", 0.5)),
                                    max_iter=20000), True).fit(X, y)
    if family == "bayesian_ridge":
        return _pipeline(BayesianRidge(), True).fit(X, y)
    if family == "ard":
        return _pipeline(ARDRegression(max_iter=500), True).fit(X, y)
    if family == "linear_regression":
        return _pipeline(LinearRegression(), True).fit(X, y)
    if family == "huber":
        return _pipeline(HuberRegressor(alpha=float(p.get("alpha", 0.01)), epsilon=float(p.get("epsilon", 1.35)),
                                        max_iter=2000), True).fit(X, y)
    if family == "sgd":
        return _pipeline(SGDRegressor(alpha=float(p.get("alpha", 0.001)), max_iter=5000, random_state=42,
                                      learning_rate="adaptive", eta0=0.001), True).fit(X, y)
    if family == "pls":
        return _pipeline(PLSRegression(n_components=int(p.get("n_components", 2)), scale=False), True).fit(X, y)
    if family == "svr":
        return _pipeline(SVR(C=float(p.get("C", 1.0)), epsilon=float(p.get("epsilon", 0.01)),
                             gamma=p.get("gamma", "scale")), True).fit(X, y)
    if family == "kernel_ridge":
        return _pipeline(KernelRidge(alpha=float(p.get("alpha", 1.0)), kernel=p.get("kernel", "rbf")), True).fit(X, y)
    if family == "gaussian_process":
        return _pipeline(GaussianProcessRegressor(random_state=42, normalize_y=True,
                                                  alpha=float(p.get("alpha", 0.01))), True).fit(X, y)
    if family == "knn":
        return _pipeline(KNeighborsRegressor(n_neighbors=int(p.get("n_neighbors", 5)),
                                             weights=p.get("weights", "distance")), True).fit(X, y)
    if family == "decision_tree":
        return _pipeline(DecisionTreeRegressor(max_depth=p.get("max_depth", 4),
                                               min_samples_leaf=int(p.get("min_samples_leaf", 4)),
                                               random_state=42), False).fit(X, y)
    if family == "random_forest":
        return _pipeline(RandomForestRegressor(n_estimators=int(p.get("n_estimators", 300)),
                                               max_depth=p.get("max_depth"),
                                               min_samples_leaf=int(p.get("min_samples_leaf", 2)),
                                               random_state=42, n_jobs=2), False).fit(X, y)
    if family == "extra_trees":
        return _pipeline(ExtraTreesRegressor(n_estimators=int(p.get("n_estimators", 300)),
                                             max_depth=p.get("max_depth"),
                                             min_samples_leaf=int(p.get("min_samples_leaf", 2)),
                                             random_state=42, n_jobs=2), False).fit(X, y)
    if family == "bagging":
        return _pipeline(BaggingRegressor(n_estimators=int(p.get("n_estimators", 200)),
                                          max_samples=float(p.get("max_samples", 0.8)),
                                          random_state=42), False).fit(X, y)
    if family == "adaboost":
        return _pipeline(AdaBoostRegressor(n_estimators=int(p.get("n_estimators", 100)),
                                           learning_rate=float(p.get("learning_rate", 0.1)),
                                           random_state=42), False).fit(X, y)
    if family == "gradient_boosting":
        return _pipeline(GradientBoostingRegressor(n_estimators=int(p.get("n_estimators", 200)),
                                                   learning_rate=float(p.get("learning_rate", 0.05)),
                                                   max_depth=int(p.get("max_depth", 2)),
                                                   min_samples_leaf=int(p.get("min_samples_leaf", 4)),
                                                   random_state=42), False).fit(X, y)
    if family == "hist_gradient_boosting":
        hp = {"max_iter": 300, "learning_rate": 0.05, "max_depth": 4, "l2_regularization": 1.0,
              "min_samples_leaf": 20, "random_state": 42}
        hp.update({k: v for k, v in p.items() if v is not None})
        return _pipeline(HistGradientBoostingRegressor(**hp), False).fit(X, y)
    if family == "mlp":
        return _pipeline(MLPRegressor(hidden_layer_sizes=tuple(p.get("hidden_layer_sizes", (32,))),
                                      alpha=float(p.get("alpha", 0.01)), max_iter=3000, random_state=42), True).fit(X, y)
    raise ValueError(f"Unknown model family: {family}")


def fit_ridge(X_train: pd.DataFrame, y_train: pd.Series, alpha: float = 1.0) -> Pipeline:
    return fit_candidate("ridge", X_train, y_train, {"alpha": alpha})


def fit_histgb(X_train: pd.DataFrame, y_train: pd.Series, params: dict | None = None) -> Pipeline:
    return fit_candidate("hist_gradient_boosting", X_train, y_train, params)


def fit_extra_trees(X_train: pd.DataFrame, y_train: pd.Series, params: dict | None = None) -> Pipeline:
    return fit_candidate("extra_trees", X_train, y_train, params)


def save_artifact(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(obj, path)


def load_artifact(path: Path):
    return joblib.load(path)


def artifactable_path(rel_path: str) -> Path:
    from Shared.config import ROOT
    p = Path(rel_path)
    return p if p.is_absolute() else ROOT / p


def predict_ratio_batch(model, X: pd.DataFrame) -> np.ndarray:
    return np.asarray(model.predict(X), dtype=float).ravel()


def predict_ratio(model_name: str, artifact_path: str | None, row: pd.DataFrame) -> float:
    """Predict price ratio (future price / current price) for one feature row."""
    if model_name == "naive_last_price":
        return 1.0
    if model_name == "median_ratio":
        art = load_artifact(artifactable_path(artifact_path or ""))
        return float(art["median_ratio"])
    model = load_artifact(artifactable_path(artifact_path or ""))
    return float(predict_ratio_batch(model, make_X(row))[0])


def clip_ratio(ratio: float, bounds: tuple[float, float] | list[float] | None) -> float:
    lo, hi = (0.5, 2.0)
    if bounds is not None and len(bounds) == 2:
        lo, hi = float(bounds[0]), float(bounds[1])
    return float(np.clip(ratio, lo, hi))


def geometric_path(p0: float, p7: float, p30: float, days: int = 30) -> pd.DataFrame:
    """30-day path anchored on direct day-7 and day-30 predictions (geometric interpolation)."""
    rows = []
    p0 = max(float(p0), 1e-6); p7 = max(float(p7), 1e-6); p30 = max(float(p30), 1e-6)
    for k in range(1, days + 1):
        if k <= 7:
            val = p0 * (p7 / p0) ** (k / 7.0)
        else:
            val = p7 * (p30 / p7) ** ((k - 7) / 23.0)
        rows.append({"lead_day": k, "predicted_price": round(float(val), 2)})
    return pd.DataFrame(rows)


def json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (pd.Timestamp,)):
        return str(o)
    return str(o)
