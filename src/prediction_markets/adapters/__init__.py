"""Adapters that convert raw platform-specific models into normalized models."""

from prediction_markets.adapters.base import MarketAdapter
from prediction_markets.adapters.kalshi import KalshiAdapter
from prediction_markets.adapters.polymarket import PolymarketAdapter

__all__ = ["MarketAdapter", "KalshiAdapter", "PolymarketAdapter"]
