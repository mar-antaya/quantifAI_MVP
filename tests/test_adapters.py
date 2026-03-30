"""Tests for adapters — verifying correct normalization from raw → unified models."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from prediction_markets.adapters.kalshi import KalshiAdapter
from prediction_markets.adapters.polymarket import PolymarketAdapter
from prediction_markets.models.normalized import MarketStatus, Platform

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


# ---------- Polymarket adapter ----------


class TestPolymarketAdapter:
    def setup_method(self) -> None:
        self.adapter = PolymarketAdapter()

    def test_normalize_market_basic_fields(self) -> None:
        raw = _load("polymarket_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.platform == Platform.POLYMARKET
        assert m.platform_id == "12345"
        assert m.question == "Will Bitcoin exceed $100k by end of 2026?"
        assert m.slug == "will-bitcoin-exceed-100k-by-end-of-2026"

    def test_normalize_market_status_from_booleans(self) -> None:
        """active=True, closed=False → ACTIVE."""
        raw = _load("polymarket_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.status == MarketStatus.ACTIVE

    def test_normalize_market_status_closed(self) -> None:
        raw = _load("polymarket_market.json")
        raw["active"] = False
        raw["closed"] = True
        m = self.adapter.normalize_market(raw)
        assert m.status == MarketStatus.CLOSED

    def test_normalize_market_status_settled(self) -> None:
        raw = _load("polymarket_market.json")
        raw["archived"] = True
        m = self.adapter.normalize_market(raw)
        assert m.status == MarketStatus.SETTLED

    def test_outcomes_parsed_from_json_strings(self) -> None:
        """JSON-encoded outcomes strings are parsed into Outcome objects."""
        raw = _load("polymarket_market.json")
        m = self.adapter.normalize_market(raw)
        assert len(m.outcomes) == 2
        assert m.outcomes[0].name == "Yes"
        assert m.outcomes[0].price == Decimal("0.65")
        assert m.outcomes[1].name == "No"
        assert m.outcomes[1].price == Decimal("0.35")

    def test_volume_converted_from_string(self) -> None:
        """String volume '5000000' → Decimal 5000000."""
        raw = _load("polymarket_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.volume == Decimal("5000000.0")  # Uses volumeNum when available

    def test_dates_normalized(self) -> None:
        """startDate → open_time, endDate → close_time."""
        raw = _load("polymarket_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.open_time is not None
        assert m.close_time is not None
        assert m.open_time.year == 2026

    def test_url_generated(self) -> None:
        raw = _load("polymarket_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.url == "https://polymarket.com/event/will-bitcoin-exceed-100k-by-end-of-2026"

    def test_normalize_event(self) -> None:
        raw = _load("polymarket_event.json")
        e = self.adapter.normalize_event(raw)
        assert e.platform == Platform.POLYMARKET
        assert e.platform_id == "9001"
        assert e.title == "Bitcoin Price Milestones 2026"
        assert len(e.markets) == 2
        assert e.series_ticker == "crypto-prices"

    def test_normalize_markets_bare_array(self) -> None:
        """Polymarket returns bare arrays — adapter handles this."""
        raw = _load("polymarket_market.json")
        markets = self.adapter.normalize_markets([raw])
        assert len(markets) == 1
        assert markets[0].platform == Platform.POLYMARKET

    def test_normalize_events_bare_array(self) -> None:
        raw = _load("polymarket_event.json")
        events = self.adapter.normalize_events([raw])
        assert len(events) == 1


# ---------- Kalshi adapter ----------


class TestKalshiAdapter:
    def setup_method(self) -> None:
        self.adapter = KalshiAdapter()

    def test_normalize_market_basic_fields(self) -> None:
        raw = _load("kalshi_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.platform == Platform.KALSHI
        assert m.platform_id == "INXD-26MAR20-B5500"
        assert m.event_id == "INXD-26MAR20"
        assert m.question == "S&P 500 closes up 0.50% or more"

    def test_normalize_market_status_from_enum(self) -> None:
        """Kalshi 'open' → ACTIVE."""
        raw = _load("kalshi_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.status == MarketStatus.ACTIVE

    def test_normalize_market_status_settled(self) -> None:
        raw = _load("kalshi_market.json")
        raw["status"] = "settled"
        m = self.adapter.normalize_market(raw)
        assert m.status == MarketStatus.SETTLED

    def test_prices_converted_from_cents_to_decimal(self) -> None:
        """Kalshi cents (42) and dollar strings ('0.4200') → Decimal."""
        raw = _load("kalshi_market.json")
        m = self.adapter.normalize_market(raw)
        assert len(m.outcomes) == 2
        # Yes outcome — last_price_dollars = "0.4300"
        yes = m.outcomes[0]
        assert yes.name == "S&P 500 up 0.50%+"
        assert yes.price == Decimal("0.4300")
        assert yes.price_bid == Decimal("0.4200")
        assert yes.price_ask == Decimal("0.4400")
        # No outcome
        no = m.outcomes[1]
        assert no.name == "S&P 500 up <0.50%"
        assert no.price == Decimal("0.5700")  # 1 - 0.4300

    def test_volume_from_integer(self) -> None:
        """Integer volume 15000 → Decimal."""
        raw = _load("kalshi_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.volume == Decimal("15000")

    def test_liquidity_from_dollar_string(self) -> None:
        """Dollar string '500.0000' preferred over cent integer."""
        raw = _load("kalshi_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.liquidity == Decimal("500.0000")

    def test_dates_normalized(self) -> None:
        """open_time → open_time, close_time → close_time."""
        raw = _load("kalshi_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.open_time is not None
        assert m.close_time is not None

    def test_resolution_source(self) -> None:
        raw = _load("kalshi_market.json")
        m = self.adapter.normalize_market(raw)
        assert m.resolution_source == "Resolves based on S&P 500 index level at 4:00 PM ET."

    def test_normalize_event(self) -> None:
        raw = _load("kalshi_event.json")
        e = self.adapter.normalize_event(raw)
        assert e.platform == Platform.KALSHI
        assert e.platform_id == "INXD-26MAR20"
        assert e.title == "S&P 500 daily return on Mar 20"
        assert e.series_ticker == "INXD"
        assert e.mutually_exclusive is True
        assert len(e.markets) == 2

    def test_event_volume_aggregated(self) -> None:
        """Event volume is sum of nested market volumes."""
        raw = _load("kalshi_event.json")
        e = self.adapter.normalize_event(raw)
        assert e.volume == Decimal("37000")  # 15000 + 22000

    def test_normalize_markets_wrapped_envelope(self) -> None:
        """Kalshi wraps in {"markets": [...], "cursor": "..."} — adapter unwraps."""
        raw = _load("kalshi_market.json")
        envelope = {"markets": [raw], "cursor": "abc"}
        markets = self.adapter.normalize_markets(envelope)
        assert len(markets) == 1
        assert markets[0].platform == Platform.KALSHI

    def test_normalize_events_wrapped_envelope(self) -> None:
        raw = _load("kalshi_event.json")
        envelope = {"events": [raw], "cursor": "xyz"}
        events = self.adapter.normalize_events(envelope)
        assert len(events) == 1


# ---------- Cross-platform consistency ----------


class TestCrossPlatformConsistency:
    """Verify that both adapters produce structurally consistent normalized models."""

    def test_both_produce_same_model_type(self) -> None:
        pm_adapter = PolymarketAdapter()
        k_adapter = KalshiAdapter()

        pm_market = pm_adapter.normalize_market(_load("polymarket_market.json"))
        k_market = k_adapter.normalize_market(_load("kalshi_market.json"))

        # Same model class
        assert type(pm_market) is type(k_market)
        # Both have outcomes
        assert len(pm_market.outcomes) >= 2
        assert len(k_market.outcomes) >= 2

    def test_prices_in_same_range(self) -> None:
        """Both should produce prices in [0, 1] range."""
        pm_adapter = PolymarketAdapter()
        k_adapter = KalshiAdapter()

        pm_market = pm_adapter.normalize_market(_load("polymarket_market.json"))
        k_market = k_adapter.normalize_market(_load("kalshi_market.json"))

        for outcome in pm_market.outcomes + k_market.outcomes:
            assert Decimal("0") <= outcome.price <= Decimal("1"), (
                f"Price {outcome.price} out of [0,1] range for {outcome.name}"
            )

    def test_volumes_are_decimal(self) -> None:
        """Both string and int volumes should become Decimal."""
        pm_adapter = PolymarketAdapter()
        k_adapter = KalshiAdapter()

        pm_market = pm_adapter.normalize_market(_load("polymarket_market.json"))
        k_market = k_adapter.normalize_market(_load("kalshi_market.json"))

        assert isinstance(pm_market.volume, Decimal)
        assert isinstance(k_market.volume, Decimal)

    def test_status_values_consistent(self) -> None:
        """Both should map to the same MarketStatus enum values."""
        pm_adapter = PolymarketAdapter()
        k_adapter = KalshiAdapter()

        pm_market = pm_adapter.normalize_market(_load("polymarket_market.json"))
        k_market = k_adapter.normalize_market(_load("kalshi_market.json"))

        assert pm_market.status == MarketStatus.ACTIVE
        assert k_market.status == MarketStatus.ACTIVE

    def test_events_both_have_markets(self) -> None:
        pm_adapter = PolymarketAdapter()
        k_adapter = KalshiAdapter()

        pm_event = pm_adapter.normalize_event(_load("polymarket_event.json"))
        k_event = k_adapter.normalize_event(_load("kalshi_event.json"))

        assert len(pm_event.markets) > 0
        assert len(k_event.markets) > 0
        # All nested markets should be NormalizedMarket
        for m in pm_event.markets + k_event.markets:
            assert hasattr(m, "platform")
            assert hasattr(m, "outcomes")
