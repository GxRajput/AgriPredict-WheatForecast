"""API tests with FastAPI TestClient (no network)."""
import importlib

import pytest
from fastapi.testclient import TestClient

from Machine_Learning.Inference import predict as engine


@pytest.fixture(scope="module")
def client():
    app_module = importlib.import_module("Prediction_Service.app")
    with TestClient(app_module.app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] in ("ok", "degraded")
    assert body["service"]


def test_unsupported_horizon(client):
    r = client.get("/api/v1/forecast/14")
    assert r.status_code == 400
    assert r.json()["detail"]["status"] == "UNSUPPORTED_HORIZON"


def test_unsupported_market_and_crop(client):
    r = client.get("/api/v1/forecast/7", params={"market": "Multan"})
    assert r.status_code == 400
    r2 = client.get("/api/v1/market/latest", params={"crop": "Rice"})
    assert r2.status_code == 400


def test_admin_requires_token(client):
    r = client.post("/api/v1/admin/collect")
    assert r.status_code in (401, 503)


def test_latest_price_endpoint(client):
    r = client.get("/api/v1/market/latest")
    assert r.status_code in (200, 503)
    if r.status_code == 503:
        assert r.json()["status"] in ("INSUFFICIENT_VERIFIED_DATA", "MODEL_NOT_AVAILABLE")
    else:
        b = r.json()
        assert b["market"] == "Layyah Mandi" and b["crop"] == "Wheat" and b["unit"] == "PKR per 40 kg"


def test_model_not_available_response(client, monkeypatch):
    monkeypatch.setattr(engine, "generate_forecast", lambda h, save=False: (_ for _ in ()).throw(engine.ForecastError("MODEL_NOT_AVAILABLE", "no model")))
    app_module = importlib.import_module("Prediction_Service.app")
    app_module._CACHE.clear()
    r = client.get("/api/v1/forecast/7")
    assert r.status_code == 503
    assert r.json()["status"] == "MODEL_NOT_AVAILABLE"
    app_module._CACHE.clear()


def test_insufficient_data_response(client, monkeypatch):
    monkeypatch.setattr(engine, "generate_forecast", lambda h, save=False: (_ for _ in ()).throw(engine.ForecastError("INSUFFICIENT_VERIFIED_DATA", "few obs")))
    app_module = importlib.import_module("Prediction_Service.app")
    app_module._CACHE.clear()
    r = client.get("/api/v1/forecast/30")
    assert r.status_code == 503
    assert r.json()["status"] == "INSUFFICIENT_VERIFIED_DATA"
    app_module._CACHE.clear()


def test_system_status(client):
    r = client.get("/api/v1/system/status")
    assert r.status_code == 200
    assert r.json()["supported"]["horizons_days"] == [7, 30]


def test_data_quality(client):
    r = client.get("/api/v1/data/quality")
    assert r.status_code == 200
    assert r.json()["market"] == "Layyah Mandi"
