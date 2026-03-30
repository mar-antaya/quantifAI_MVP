"""Prediction Markets Normalizer — unified Pydantic models for Polymarket & Kalshi."""

from prediction_markets.client import PredictionMarketsClient
from prediction_markets.models.normalized import (
    MarketStatus,
    NormalizedEvent,
    NormalizedMarket,
    Outcome,
    Platform,
)

__all__ = [
    "PredictionMarketsClient",
    "NormalizedEvent",
    "NormalizedMarket",
    "MarketStatus",
    "Outcome",
    "Platform",
]
