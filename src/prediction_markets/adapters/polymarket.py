"""Adapter that normalizes Polymarket Gamma API responses.

Handles:
- camelCase → normalized field names
- JSON-encoded strings (outcomes, outcomePrices, clobTokenIds) → parsed lists
- String-typed numerics (volume, liquidity) → Decimal
- Separate status booleans (active, closed, archived) → MarketStatus enum
- Bare array responses → list of normalized models
- Decimal probabilities [0, 1] (already correct, no conversion needed)
"""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation

from prediction_markets.adapters.base import MarketAdapter
from prediction_markets.models.normalized import (
    MarketStatus,
    NormalizedEvent,
    NormalizedMarket,
    Outcome,
    Platform,
)
from prediction_markets.models.polymarket import PolymarketEvent, PolymarketMarket


def _safe_decimal(value: str | float | int | None) -> Decimal:
    """Safely convert a value to Decimal, defaulting to 0."""
    if value is None:
        return Decimal("0")
    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError):
        return Decimal("0")


def _parse_json_string_list(value: str | None) -> list[str]:
    """Parse a JSON-encoded string array like '["Yes","No"]' into a Python list."""
    if not value:
        return []
    try:
        parsed = json.loads(value)
        if isinstance(parsed, list):
            return [str(item) for item in parsed]
    except (json.JSONDecodeError, TypeError):
        pass
    return []


def _polymarket_status(
    active: bool | None,
    closed: bool | None,
    archived: bool | None,
) -> MarketStatus:
    """Derive MarketStatus from Polymarket's separate boolean flags."""
    if archived:
        return MarketStatus.SETTLED
    if closed:
        return MarketStatus.CLOSED
    if active:
        return MarketStatus.ACTIVE
    if active is False and not closed:
        return MarketStatus.UPCOMING
    return MarketStatus.UNKNOWN


class PolymarketAdapter(MarketAdapter):
    """Converts raw Polymarket API responses into normalized models."""

    def normalize_market(self, raw: dict[str, object]) -> NormalizedMarket:
        pm = PolymarketMarket.model_validate(raw)

        outcome_names = _parse_json_string_list(pm.outcomes)
        outcome_prices = _parse_json_string_list(pm.outcome_prices)

        outcomes: list[Outcome] = []
        for i, name in enumerate(outcome_names):
            price = (
                _safe_decimal(outcome_prices[i])
                if i < len(outcome_prices) else Decimal("0")
            )
            outcomes.append(Outcome(name=name, price=price))

        url = f"https://polymarket.com/event/{pm.slug}" if pm.slug else None
        vol = pm.volume_num if pm.volume_num is not None else pm.volume
        liq = pm.liquidity_num if pm.liquidity_num is not None else pm.liquidity

        return NormalizedMarket(
            platform=Platform.POLYMARKET,
            platform_id=pm.id,
            slug=pm.slug,
            question=pm.question or "",
            description=pm.description,
            category=pm.category,
            status=_polymarket_status(pm.active, pm.closed, pm.archived),
            outcomes=outcomes,
            volume=_safe_decimal(vol),
            volume_24h=_safe_decimal(pm.volume_24hr),
            liquidity=_safe_decimal(liq),
            open_interest=_safe_decimal(pm.open_interest),
            open_time=pm.start_date,
            close_time=pm.end_date,
            created_at=pm.created_at,
            updated_at=pm.updated_at,
            resolution_source=pm.resolution_source,
            result=pm.resolved_by,
            url=url,
            raw=raw,
        )

    def normalize_event(self, raw: dict[str, object]) -> NormalizedEvent:
        pe = PolymarketEvent.model_validate(raw)

        markets = [
            self.normalize_market(m)
            for m in _dicts_from_models(pe.markets)
        ]

        url = f"https://polymarket.com/event/{pe.slug}" if pe.slug else None

        return NormalizedEvent(
            platform=Platform.POLYMARKET,
            platform_id=pe.id,
            slug=pe.slug,
            title=pe.title or "",
            description=pe.description,
            category=pe.category,
            volume=_safe_decimal(pe.volume),
            liquidity=_safe_decimal(pe.liquidity),
            open_interest=_safe_decimal(pe.open_interest),
            markets=markets,
            series_ticker=pe.series_slug,
            start_time=pe.start_date,
            end_time=pe.end_date,
            created_at=pe.created_at,
            updated_at=pe.updated_at,
            url=url,
            raw=raw,
        )

    def normalize_markets(
        self, raw_response: dict[str, object] | list[object],
    ) -> list[NormalizedMarket]:
        if isinstance(raw_response, list):
            return [
                self.normalize_market(item)  # type: ignore[arg-type]
                for item in raw_response
            ]
        items = raw_response.get("markets", raw_response.get("data", []))
        return [self.normalize_market(item) for item in items]  # type: ignore[arg-type]

    def normalize_events(
        self, raw_response: dict[str, object] | list[object],
    ) -> list[NormalizedEvent]:
        if isinstance(raw_response, list):
            return [
                self.normalize_event(item)  # type: ignore[arg-type]
                for item in raw_response
            ]
        items = raw_response.get("events", raw_response.get("data", []))
        return [self.normalize_event(item) for item in items]  # type: ignore[arg-type]


def _dicts_from_models(models: list[PolymarketMarket]) -> list[dict[str, object]]:
    """Convert already-parsed Pydantic models back to dicts for re-normalization."""
    return [m.model_dump(by_alias=True) for m in models]
