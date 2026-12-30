"""Pydantic response schemas for the prediction service."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    time_pkt: str
    database: str


class LatestPriceResponse(BaseModel):
    status: str
    market: str
    crop: str
    date: Optional[str]
    price_40kg: Optional[float]
    unit: str
    source: str
    days_since_latest: Optional[int]
    stale: bool
    message: Optional[str] = None


class ForecastDay(BaseModel):
    lead_day: int
    forecast_date: str
    predicted_price: float
    currency: str
    unit: str
    expected_change: float
    expected_change_pct: Optional[float]
    lower_interval: float
    upper_interval: float


class ForecastResponse(BaseModel):
    status: str
    target_crop: str
    target_market: str
    horizon_days: int
    generated_at: str
    latest_actual_price: float
    latest_actual_price_date: str
    model_version: str
    model_used: str
    trend: str
    summary: dict[str, Any]
    uncertainty: dict[str, Any]
    warnings: list[dict[str, Any]]
    forecast: list[ForecastDay]


class ErrorResponse(BaseModel):
    status: str
    message: str
