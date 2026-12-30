# 12. Prediction Service (FastAPI) Documentation

Start: `RUN_API.bat` or
`.venv\Scripts\python.exe Prediction_Service\start_api.py`.
Address: <http://127.0.0.1:8000> (local only). Interactive docs: `/docs`.

## Public endpoints (verified with real requests)

| Method | Path | Purpose | Verified |
|---|---|---|---|
| GET | `/health` | Service and database health | 200 |
| GET | `/api/v1/market/latest` | Latest verified Layyah wheat price and freshness | 200 |
| GET | `/api/v1/market/history?limit=365&start=&end=` | Verified history (newest first, then sorted) | 200 |
| GET | `/api/v1/forecast/7` | 7-day forecast with intervals and warnings | 200 |
| GET | `/api/v1/forecast/30` | 30-day forecast | 200 |
| GET | `/api/v1/forecast/summary` | Short summary of both horizons | 200 |
| GET | `/api/v1/forecast/explanation` | English + Urdu explanation of the latest forecast | 200 |
| GET | `/api/v1/model/info` | Active model, parameters, test metrics, model card | 200 |
| GET | `/api/v1/data/quality` | Counts, flagged outliers, coverage summary, recent problems | 200 |
| GET | `/api/v1/system/status` | Engine status, observations, model version, supported scope | 200 |

## Error behaviour (verified)

| Case | Response |
|---|---|
| Unsupported horizon (for example `/forecast/14`) | 400 with `{"detail": {"status": "UNSUPPORTED_HORIZON", ...}}` |
| Wrong crop or market query (`?crop=rice`) | 400 `UNSUPPORTED_CROP` / `UNSUPPORTED_MARKET` |
| No trained model | 503 `MODEL_NOT_AVAILABLE` |
| Not enough verified data | 422 or 503 `INSUFFICIENT_VERIFIED_DATA` |
| Admin endpoint without token configured | 503 `ADMIN_NOT_CONFIGURED` |
| Admin endpoint with wrong token | 401 |

## Admin endpoints (protected)

| Method | Path | Action |
|---|---|---|
| POST | `/api/v1/admin/collect` | Run authorised AMIS collection |
| POST | `/api/v1/admin/retrain` | Retrain, validate and promote only if better |
| POST | `/api/v1/admin/validate` | Compare active model with the latest validation |
| POST | `/api/v1/admin/rollback` | Restore the previous production model |

Header: `X-Admin-Token: <token>`. Token comes from `.env`:

```
AGRIPREDICT_ADMIN_TOKEN=change-this-to-a-long-random-value
```

The token is never stored in code, logs or reports. Keep `.env` out of Git (already ignored).

## Example forecast response (actual fields)

```json
{
  "status": "OK_WITH_WARNINGS",
  "target_crop": "Wheat", "target_market": "Layyah Mandi",
  "district": "Layyah", "province": "Punjab", "country": "Pakistan",
  "currency": "PKR", "unit": "PKR per 40 kg",
  "horizon_days": 7,
  "generated_at": "2026-12-29T17:07:37+05:00",
  "latest_actual_price": 4800.0,
  "latest_actual_price_date": "2026-10-27",
  "data_freshness_days": 47,
  "model_version": "v1.0.0",
  "model_used": "ridge",
  "trend": "increasing",
  "summary": {"min_predicted_price": 4821.76, "max_predicted_price": 4954.43,
              "average_predicted_price": 4887.85, "expected_change_pkr": 154.43,
              "expected_change_pct": 3.22},
  "uncertainty": {"method": "validation residual standard deviation, normal approximation (95% interval)",
                  "sigma_7day_pkr": 174.49},
  "warnings": [{"code": "STALE_DATA", "message": "..."}],
  "forecast": [{"lead_day": 1, "forecast_date": "...", "predicted_price": 4821.76,
                "lower_interval": ..., "upper_interval": ...}]
}
```

## Caching

Market latest, forecast values, summary and explanation are cached briefly in memory so repeated
requests do not reload models. Admin operations and new data clear or bypass the cache.

## Security notes

- Binds to `127.0.0.1` only by default; not exposed to the internet.
- CORS is restricted (see `app.py`); adjust only for the Android demo origin.
- Response models limit which fields leave the service.
- Admin actions are protected by a token and logged.
- No model pickle is loaded from an untrusted source; artifacts are local files produced here.

## Run on a different port

```
set AGRIPREDICT_API_PORT=8010
RUN_API.bat
```

(the project's config reads `.env`; the independence test used port 8011 this way)
