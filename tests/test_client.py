"""Tests for the unified PredictionMarketsClient.

Uses respx to mock HTTP requests so no real API calls are made.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import httpx

if TYPE_CHECKING:
    import respx

from prediction_markets.client import PredictionMarketsClient
from prediction_markets.models.normalized import MarketStatus, Platform

FIXTURES = Path(__file__).parent / "fixtures"

KALSHI_BASE = "https://api.elections.kalshi.com/trade-api/v2"
POLYMARKET_BASE = "https://gamma-api.polymarket.com"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


# ------------------------------------------------------------------
# get_markets
# ------------------------------------------------------------------


class TestGetMarkets:
    async def test_returns_markets_from_both_platforms(self, respx_mock: respx.MockRouter) -> None:
        pm_raw = _load("polymarket_market.json")
        k_raw = _load("kalshi_market.json")

        respx_mock.get(f"{POLYMARKET_BASE}/markets").mock(
            return_value=httpx.Response(200, json=[pm_raw]),
        )
        respx_mock.get(f"{KALSHI_BASE}/markets").mock(
            return_value=httpx.Response(200, json={"markets": [k_raw], "cursor": ""}),
        )

        async with PredictionMarketsClient() as client:
            markets = await client.get_markets()

        assert len(markets) == 2
        platforms = {m.platform for m in markets}
        assert platforms == {Platform.POLYMARKET, Platform.KALSHI}

    async def test_filter_single_platform(self, respx_mock: respx.MockRouter) -> None:
        k_raw = _load("kalshi_market.json")

        respx_mock.get(f"{KALSHI_BASE}/markets").mock(
            return_value=httpx.Response(200, json={"markets": [k_raw], "cursor": ""}),
        )

        async with PredictionMarketsClient() as client:
            markets = await client.get_markets(platforms=[Platform.KALSHI])

        assert len(markets) == 1
        assert markets[0].platform == Platform.KALSHI

    async def test_sorted_by_volume_descending(self, respx_mock: respx.MockRouter) -> None:
        pm_raw = _load("polymarket_market.json")  # volume 5_000_000
        k_raw = _load("kalshi_market.json")  # volume 15_000

        respx_mock.get(f"{POLYMARKET_BASE}/markets").mock(
            return_value=httpx.Response(200, json=[pm_raw]),
        )
        respx_mock.get(f"{KALSHI_BASE}/markets").mock(
            return_value=httpx.Response(200, json={"markets": [k_raw], "cursor": ""}),
        )

        async with PredictionMarketsClient() as client:
            markets = await client.get_markets()

        assert markets[0].volume > markets[1].volume

    async def test_graceful_degradation_on_platform_error(
        self, respx_mock: respx.MockRouter,
    ) -> None:
        """If one platform fails, results from the other are still returned."""
        pm_raw = _load("polymarket_market.json")

        respx_mock.get(f"{POLYMARKET_BASE}/markets").mock(
            return_value=httpx.Response(200, json=[pm_raw]),
        )
        respx_mock.get(f"{KALSHI_BASE}/markets").mock(
            return_value=httpx.Response(500),
        )

        async with PredictionMarketsClient() as client:
            markets = await client.get_markets()

        assert len(markets) == 1
        assert markets[0].platform == Platform.POLYMARKET


# ------------------------------------------------------------------
# get_market (single)
# ------------------------------------------------------------------


class TestGetMarket:
    async def test_get_kalshi_market(self, respx_mock: respx.MockRouter) -> None:
        k_raw = _load("kalshi_market.json")

        respx_mock.get(f"{KALSHI_BASE}/markets/INXD-26MAR20-B5500").mock(
            return_value=httpx.Response(200, json={"market": k_raw}),
        )

        async with PredictionMarketsClient() as client:
            market = await client.get_market(Platform.KALSHI, "INXD-26MAR20-B5500")

        assert market.platform == Platform.KALSHI
        assert market.platform_id == "INXD-26MAR20-B5500"
        assert market.status == MarketStatus.ACTIVE

    async def test_get_polymarket_market(self, respx_mock: respx.MockRouter) -> None:
        pm_raw = _load("polymarket_market.json")

        respx_mock.get(f"{POLYMARKET_BASE}/markets/12345").mock(
            return_value=httpx.Response(200, json=pm_raw),
        )

        async with PredictionMarketsClient() as client:
            market = await client.get_market(Platform.POLYMARKET, "12345")

        assert market.platform == Platform.POLYMARKET
        assert market.platform_id == "12345"


# ------------------------------------------------------------------
# get_events
# ------------------------------------------------------------------


class TestGetEvents:
    async def test_returns_events_from_both_platforms(self, respx_mock: respx.MockRouter) -> None:
        pm_raw = _load("polymarket_event.json")
        k_raw = _load("kalshi_event.json")

        respx_mock.get(f"{POLYMARKET_BASE}/events").mock(
            return_value=httpx.Response(200, json=[pm_raw]),
        )
        respx_mock.get(f"{KALSHI_BASE}/events").mock(
            return_value=httpx.Response(200, json={"events": [k_raw], "cursor": ""}),
        )

        async with PredictionMarketsClient() as client:
            events = await client.get_events()

        assert len(events) == 2
        platforms = {e.platform for e in events}
        assert platforms == {Platform.POLYMARKET, Platform.KALSHI}

    async def test_filter_single_platform(self, respx_mock: respx.MockRouter) -> None:
        pm_raw = _load("polymarket_event.json")

        respx_mock.get(f"{POLYMARKET_BASE}/events").mock(
            return_value=httpx.Response(200, json=[pm_raw]),
        )

        async with PredictionMarketsClient() as client:
            events = await client.get_events(platforms=[Platform.POLYMARKET])

        assert len(events) == 1
        assert events[0].platform == Platform.POLYMARKET

    async def test_events_sorted_by_volume(self, respx_mock: respx.MockRouter) -> None:
        pm_raw = _load("polymarket_event.json")  # volume 10_000_000
        k_raw = _load("kalshi_event.json")  # volume ~37_000

        respx_mock.get(f"{POLYMARKET_BASE}/events").mock(
            return_value=httpx.Response(200, json=[pm_raw]),
        )
        respx_mock.get(f"{KALSHI_BASE}/events").mock(
            return_value=httpx.Response(200, json={"events": [k_raw], "cursor": ""}),
        )

        async with PredictionMarketsClient() as client:
            events = await client.get_events()

        assert events[0].volume > events[1].volume

    async def test_graceful_degradation_on_event_error(
        self, respx_mock: respx.MockRouter,
    ) -> None:
        k_raw = _load("kalshi_event.json")

        respx_mock.get(f"{POLYMARKET_BASE}/events").mock(
            return_value=httpx.Response(503),
        )
        respx_mock.get(f"{KALSHI_BASE}/events").mock(
            return_value=httpx.Response(200, json={"events": [k_raw], "cursor": ""}),
        )

        async with PredictionMarketsClient() as client:
            events = await client.get_events()

        assert len(events) == 1
        assert events[0].platform == Platform.KALSHI


# ------------------------------------------------------------------
# get_event (single)
# ------------------------------------------------------------------


class TestGetEvent:
    async def test_get_kalshi_event(self, respx_mock: respx.MockRouter) -> None:
        k_raw = _load("kalshi_event.json")

        respx_mock.get(f"{KALSHI_BASE}/events/INXD-26MAR20").mock(
            return_value=httpx.Response(200, json={"event": k_raw, "markets": []}),
        )

        async with PredictionMarketsClient() as client:
            event = await client.get_event(Platform.KALSHI, "INXD-26MAR20")

        assert event.platform == Platform.KALSHI
        assert event.platform_id == "INXD-26MAR20"
        assert event.title == "S&P 500 daily return on Mar 20"

    async def test_get_polymarket_event(self, respx_mock: respx.MockRouter) -> None:
        pm_raw = _load("polymarket_event.json")

        respx_mock.get(f"{POLYMARKET_BASE}/events/9001").mock(
            return_value=httpx.Response(200, json=pm_raw),
        )

        async with PredictionMarketsClient() as client:
            event = await client.get_event(Platform.POLYMARKET, "9001")

        assert event.platform == Platform.POLYMARKET
        assert event.platform_id == "9001"
        assert len(event.markets) == 2


# ------------------------------------------------------------------
# Initialization
# ------------------------------------------------------------------


class TestClientInit:
    async def test_custom_base_urls(self, respx_mock: respx.MockRouter) -> None:
        """Custom base URLs are forwarded to platform clients."""
        k_raw = _load("kalshi_market.json")

        respx_mock.get("https://custom-kalshi.example.com/markets").mock(
            return_value=httpx.Response(200, json={"markets": [k_raw], "cursor": ""}),
        )

        client = PredictionMarketsClient(
            kalshi_base_url="https://custom-kalshi.example.com",
        )
        markets = await client.get_markets(platforms=[Platform.KALSHI])
        assert len(markets) == 1

    async def test_context_manager(self) -> None:
        """Verify async context manager protocol works."""
        async with PredictionMarketsClient() as client:
            assert isinstance(client, PredictionMarketsClient)
