"""Tests for raw Pydantic models — verifying they correctly parse the actual API shapes."""

from __future__ import annotations

import json
from pathlib import Path

from prediction_markets.models.kalshi import (
    KalshiEvent,
    KalshiGetEventResponse,
    KalshiGetEventsResponse,
    KalshiGetMarketResponse,
    KalshiGetMarketsResponse,
    KalshiMarket,
)
from prediction_markets.models.polymarket import PolymarketEvent, PolymarketMarket

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


# ---------- Polymarket raw models ----------


class TestPolymarketMarket:
    def test_parse_fixture(self) -> None:
        raw = _load("polymarket_market.json")
        m = PolymarketMarket.model_validate(raw)
        assert m.id == "12345"
        assert m.question == "Will Bitcoin exceed $100k by end of 2026?"
        assert m.condition_id == "0xabc123def456"
        assert m.slug == "will-bitcoin-exceed-100k-by-end-of-2026"

    def test_outcomes_are_json_strings(self) -> None:
        """Polymarket encodes outcomes as JSON strings, not arrays."""
        raw = _load("polymarket_market.json")
        m = PolymarketMarket.model_validate(raw)
        assert isinstance(m.outcomes, str)
        assert json.loads(m.outcomes) == ["Yes", "No"]
        assert isinstance(m.outcome_prices, str)
        assert json.loads(m.outcome_prices) == ["0.65", "0.35"]

    def test_volume_is_string(self) -> None:
        """Polymarket returns volume as a string, not a number."""
        raw = _load("polymarket_market.json")
        m = PolymarketMarket.model_validate(raw)
        assert isinstance(m.volume, str)
        assert m.volume == "5000000"
        # But also has numeric version
        assert m.volume_num == 5000000.0

    def test_status_booleans(self) -> None:
        """Polymarket uses separate booleans for status (vs Kalshi's enum)."""
        raw = _load("polymarket_market.json")
        m = PolymarketMarket.model_validate(raw)
        assert m.active is True
        assert m.closed is False
        assert m.archived is False


class TestPolymarketEvent:
    def test_parse_fixture(self) -> None:
        raw = _load("polymarket_event.json")
        e = PolymarketEvent.model_validate(raw)
        assert e.id == "9001"
        assert e.title == "Bitcoin Price Milestones 2026"
        assert len(e.markets) == 2

    def test_nested_markets_parsed(self) -> None:
        raw = _load("polymarket_event.json")
        e = PolymarketEvent.model_validate(raw)
        assert e.markets[0].question == "Will Bitcoin exceed $100k by end of 2026?"
        assert e.markets[1].question == "Will Bitcoin exceed $150k by end of 2026?"


# ---------- Kalshi raw models ----------


class TestKalshiMarket:
    def test_parse_fixture(self) -> None:
        raw = _load("kalshi_market.json")
        m = KalshiMarket.model_validate(raw)
        assert m.ticker == "INXD-26MAR20-B5500"
        assert m.event_ticker == "INXD-26MAR20"
        assert m.market_type == "binary"
        assert m.title == "S&P 500 closes up 0.50% or more"

    def test_prices_in_cents_and_dollars(self) -> None:
        """Kalshi provides prices in both cents (int) and dollar strings."""
        raw = _load("kalshi_market.json")
        m = KalshiMarket.model_validate(raw)
        # Cents
        assert m.yes_bid == 42
        assert m.yes_ask == 44
        # Dollar strings
        assert m.yes_bid_dollars == "0.4200"
        assert m.yes_ask_dollars == "0.4400"

    def test_status_is_enum_string(self) -> None:
        """Kalshi uses a single status enum string (vs Polymarket's booleans)."""
        raw = _load("kalshi_market.json")
        m = KalshiMarket.model_validate(raw)
        assert m.status == "open"

    def test_volume_is_integer(self) -> None:
        """Kalshi returns volume as an integer contract count."""
        raw = _load("kalshi_market.json")
        m = KalshiMarket.model_validate(raw)
        assert isinstance(m.volume, int)
        assert m.volume == 15000


class TestKalshiEvent:
    def test_parse_fixture(self) -> None:
        raw = _load("kalshi_event.json")
        e = KalshiEvent.model_validate(raw)
        assert e.event_ticker == "INXD-26MAR20"
        assert e.title == "S&P 500 daily return on Mar 20"
        assert e.mutually_exclusive is True

    def test_nested_markets(self) -> None:
        raw = _load("kalshi_event.json")
        e = KalshiEvent.model_validate(raw)
        assert len(e.markets) == 2
        assert e.markets[0].ticker == "INXD-26MAR20-B5500"


class TestKalshiResponseEnvelopes:
    def test_get_events_response(self) -> None:
        """Kalshi wraps events in {"events": [...], "cursor": "..."}."""
        raw = _load("kalshi_event.json")
        envelope = KalshiGetEventsResponse.model_validate({
            "events": [raw],
            "cursor": "next_page_token",
        })
        assert len(envelope.events) == 1
        assert envelope.cursor == "next_page_token"

    def test_get_event_response(self) -> None:
        """Kalshi single-event wraps in {"event": {...}, "markets": [...]}."""
        raw = _load("kalshi_event.json")
        market_raw = _load("kalshi_market.json")
        envelope = KalshiGetEventResponse.model_validate({
            "event": raw,
            "markets": [market_raw],
        })
        assert envelope.event.event_ticker == "INXD-26MAR20"
        assert len(envelope.markets) == 1

    def test_get_markets_response(self) -> None:
        raw = _load("kalshi_market.json")
        envelope = KalshiGetMarketsResponse.model_validate({
            "markets": [raw],
            "cursor": "",
        })
        assert len(envelope.markets) == 1

    def test_get_market_response(self) -> None:
        raw = _load("kalshi_market.json")
        envelope = KalshiGetMarketResponse.model_validate({"market": raw})
        assert envelope.market.ticker == "INXD-26MAR20-B5500"
