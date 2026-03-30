"""Adapter that normalizes Kalshi Trade API v2 responses.

Handles:
- snake_case → normalized field names
- Price in cents (0-100) → decimal probability [0, 1]
- Dollar strings ("0.6500") → Decimal
- Single status enum → MarketStatus enum
- Cursor-wrapped response envelopes → unwrapped lists
- Integer volume/open_interest → Decimal
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from prediction_markets.adapters.base import MarketAdapter
from prediction_markets.models.kalshi import KalshiEvent, KalshiMarket
from prediction_markets.models.normalized import (
    MarketStatus,
    NormalizedEvent,
    NormalizedMarket,
    Outcome,
    Platform,
)


def _cents_to_decimal(cents: int | None) -> Decimal | None:
    """Convert Kalshi cent price (0-100) to decimal probability [0, 1]."""
    if cents is None:
        return None
    return Decimal(cents) / Decimal(100)


def _dollar_str_to_decimal(dollar_str: str | None) -> Decimal | None:
    """Convert Kalshi dollar string (e.g., '0.6500') to Decimal."""
    if not dollar_str:
        return None
    try:
        return Decimal(dollar_str)
    except (InvalidOperation, ValueError):
        return None


def _safe_decimal(value: str | float | int | None) -> Decimal:
    """Safely convert a value to Decimal, defaulting to 0."""
    if value is None:
        return Decimal("0")
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _kalshi_status(status: str) -> MarketStatus:
    """Map Kalshi's status enum to our normalized MarketStatus."""
    mapping: dict[str, MarketStatus] = {
        "unopened": MarketStatus.UPCOMING,
        "initialized": MarketStatus.UPCOMING,
        "inactive": MarketStatus.UPCOMING,
        "open": MarketStatus.ACTIVE,
        "active": MarketStatus.ACTIVE,
        "closed": MarketStatus.CLOSED,
        "determined": MarketStatus.SETTLED,
        "settled": MarketStatus.SETTLED,
        "finalized": MarketStatus.SETTLED,
        "disputed": MarketStatus.CLOSED,
        "amended": MarketStatus.CLOSED,
        "paused": MarketStatus.CLOSED,
    }
    return mapping.get(status, MarketStatus.UNKNOWN)


class KalshiAdapter(MarketAdapter):
    """Converts raw Kalshi API responses into normalized models."""

    def normalize_market(self, raw: dict[str, object]) -> NormalizedMarket:
        km = KalshiMarket.model_validate(raw)

        # Prefer dollar strings (more precise) over cent integers.
        yes_price = (
            _dollar_str_to_decimal(km.yes_bid_dollars)
            or _cents_to_decimal(km.yes_bid)
        )
        no_price = (
            _dollar_str_to_decimal(km.no_bid_dollars)
            or _cents_to_decimal(km.no_bid)
        )
        yes_bid = (
            _dollar_str_to_decimal(km.yes_bid_dollars)
            or _cents_to_decimal(km.yes_bid)
        )
        yes_ask = (
            _dollar_str_to_decimal(km.yes_ask_dollars)
            or _cents_to_decimal(km.yes_ask)
        )
        no_bid = (
            _dollar_str_to_decimal(km.no_bid_dollars)
            or _cents_to_decimal(km.no_bid)
        )
        no_ask = (
            _dollar_str_to_decimal(km.no_ask_dollars)
            or _cents_to_decimal(km.no_ask)
        )

        last_price = (
            _dollar_str_to_decimal(km.last_price_dollars)
            or _cents_to_decimal(km.last_price)
        )

        yes_current = last_price or yes_price or Decimal("0")
        no_current = (
            Decimal("1") - yes_current
            if (last_price or yes_price)
            else (no_price or Decimal("0"))
        )

        outcomes = [
            Outcome(
                name=km.yes_sub_title or "Yes",
                price=yes_current,
                price_bid=yes_bid,
                price_ask=yes_ask,
            ),
            Outcome(
                name=km.no_sub_title or "No",
                price=no_current,
                price_bid=no_bid,
                price_ask=no_ask,
            ),
        ]

        volume = (
            _safe_decimal(km.volume_fp) if km.volume_fp
            else _safe_decimal(km.volume)
        )
        volume_24h = (
            _safe_decimal(km.volume_24h_fp) if km.volume_24h_fp
            else _safe_decimal(km.volume_24h)
        )
        open_interest = (
            _safe_decimal(km.open_interest_fp) if km.open_interest_fp
            else _safe_decimal(km.open_interest)
        )
        liquidity = (
            _safe_decimal(km.liquidity_dollars) if km.liquidity_dollars
            else _safe_decimal(km.liquidity)
        )

        url = (
            f"https://kalshi.com/markets/{km.event_ticker}/{km.ticker}"
            if km.ticker else None
        )

        return NormalizedMarket(
            platform=Platform.KALSHI,
            platform_id=km.ticker,
            event_id=km.event_ticker,
            question=km.title or km.subtitle or "",
            description=km.subtitle if km.title else None,
            category=km.category or None,
            status=_kalshi_status(km.status),
            outcomes=outcomes,
            volume=volume,
            volume_24h=volume_24h,
            liquidity=liquidity,
            open_interest=open_interest,
            open_time=km.open_time,
            close_time=km.close_time,
            created_at=km.created_time,
            updated_at=km.updated_time,
            resolution_source=km.rules_primary or None,
            result=km.result or None,
            url=url,
            raw=raw,
        )

    def normalize_event(self, raw: dict[str, object]) -> NormalizedEvent:
        ke = KalshiEvent.model_validate(raw)

        markets = [
            self.normalize_market(m.model_dump())
            for m in ke.markets
        ]

        total_volume = sum((m.volume for m in markets), Decimal("0"))
        total_liquidity = sum((m.liquidity for m in markets), Decimal("0"))
        total_oi = sum((m.open_interest for m in markets), Decimal("0"))

        url = (
            f"https://kalshi.com/markets/{ke.event_ticker}"
            if ke.event_ticker else None
        )

        return NormalizedEvent(
            platform=Platform.KALSHI,
            platform_id=ke.event_ticker,
            title=ke.title or "",
            description=ke.sub_title or None,
            category=ke.category or None,
            volume=total_volume,
            liquidity=total_liquidity,
            open_interest=total_oi,
            markets=markets,
            series_ticker=ke.series_ticker or None,
            mutually_exclusive=ke.mutually_exclusive,
            url=url,
            raw=raw,
        )

    def normalize_markets(
        self, raw_response: dict[str, object] | list[object],
    ) -> list[NormalizedMarket]:
        items = (
            raw_response.get("markets", [])
            if isinstance(raw_response, dict)
            else raw_response
        )
        return [self.normalize_market(item) for item in items]  # type: ignore[arg-type]

    def normalize_events(
        self, raw_response: dict[str, object] | list[object],
    ) -> list[NormalizedEvent]:
        items = (
            raw_response.get("events", [])
            if isinstance(raw_response, dict)
            else raw_response
        )
        return [self.normalize_event(item) for item in items]  # type: ignore[arg-type]
