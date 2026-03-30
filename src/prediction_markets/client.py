"""Unified async client that provides a single normalized API over Polymarket and Kalshi.

Usage::

    from prediction_markets import PredictionMarketsClient, Platform

    async with PredictionMarketsClient() as client:
        # Fetch from both platforms at once
        markets = await client.get_markets()

        # Fetch from a single platform
        kalshi_markets = await client.get_markets(platforms=[Platform.KALSHI])

        # Get a specific market
        market = await client.get_market(Platform.KALSHI, "INXD-26MAR20-B5500")

        # Search across platforms
        events = await client.get_events()
"""

from __future__ import annotations

import asyncio
from typing import Any, cast

from prediction_markets.adapters.kalshi import KalshiAdapter
from prediction_markets.adapters.polymarket import PolymarketAdapter
from prediction_markets.clients.kalshi import KalshiClient
from prediction_markets.clients.polymarket import PolymarketClient
from prediction_markets.models.normalized import (
    NormalizedEvent,
    NormalizedMarket,
    Platform,
)


class PredictionMarketsClient:
    """Unified async client that queries Polymarket and Kalshi through a single interface.

    All responses are returned as normalized Pydantic models, abstracting away
    the differences between platforms (camelCase vs snake_case, cents vs decimals,
    JSON strings vs typed fields, bare arrays vs wrapped envelopes, etc.).
    """

    def __init__(
        self,
        *,
        kalshi_base_url: str | None = None,
        polymarket_base_url: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        kalshi_kwargs: dict[str, Any] = {"timeout": timeout}
        if kalshi_base_url is not None:
            kalshi_kwargs["base_url"] = kalshi_base_url

        polymarket_kwargs: dict[str, Any] = {"timeout": timeout}
        if polymarket_base_url is not None:
            polymarket_kwargs["base_url"] = polymarket_base_url

        self._kalshi_client = KalshiClient(**kalshi_kwargs)
        self._polymarket_client = PolymarketClient(**polymarket_kwargs)
        self._kalshi_adapter = KalshiAdapter()
        self._polymarket_adapter = PolymarketAdapter()

    async def __aenter__(self) -> PredictionMarketsClient:
        return self

    async def __aexit__(self, *args: object) -> None:
        pass

    # ------------------------------------------------------------------
    # Markets
    # ------------------------------------------------------------------

    async def get_markets(
        self,
        *,
        platforms: list[Platform] | None = None,
        limit: int = 100,
    ) -> list[NormalizedMarket]:
        """Fetch markets from one or both platforms and return normalized models.

        Args:
            platforms: Platforms to query. Defaults to both.
            limit: Max results per platform.

        Returns:
            Combined list of ``NormalizedMarket`` from all requested platforms,
            sorted by volume (descending).
        """
        targets = platforms or [Platform.POLYMARKET, Platform.KALSHI]
        tasks: list[asyncio.Task[list[NormalizedMarket]]] = []

        if Platform.POLYMARKET in targets:
            tasks.append(
                asyncio.ensure_future(self._get_polymarket_markets(limit=limit)),
            )
        if Platform.KALSHI in targets:
            tasks.append(
                asyncio.ensure_future(self._get_kalshi_markets(limit=limit)),
            )

        results = await asyncio.gather(*tasks, return_exceptions=True)

        combined: list[NormalizedMarket] = []
        for result in results:
            if isinstance(result, BaseException):
                continue
            combined.extend(result)

        combined.sort(key=lambda m: m.volume, reverse=True)
        return combined

    async def get_market(
        self,
        platform: Platform,
        market_id: str,
    ) -> NormalizedMarket:
        """Fetch a single market by its platform-native identifier.

        Args:
            platform: Which platform to query.
            market_id: Polymarket numeric id or Kalshi ticker.

        Returns:
            A single ``NormalizedMarket``.

        Raises:
            httpx.HTTPStatusError: If the upstream API returns an error.
        """
        if platform == Platform.KALSHI:
            raw = await self._kalshi_client.get_market(market_id)
            return self._kalshi_adapter.normalize_market(raw.get("market", raw))
        raw = await self._polymarket_client.get_market(market_id)
        return self._polymarket_adapter.normalize_market(raw)

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    async def get_events(
        self,
        *,
        platforms: list[Platform] | None = None,
        limit: int = 100,
    ) -> list[NormalizedEvent]:
        """Fetch events from one or both platforms and return normalized models.

        Args:
            platforms: Platforms to query. Defaults to both.
            limit: Max results per platform.

        Returns:
            Combined list of ``NormalizedEvent`` from all requested platforms,
            sorted by volume (descending).
        """
        targets = platforms or [Platform.POLYMARKET, Platform.KALSHI]
        tasks: list[asyncio.Task[list[NormalizedEvent]]] = []

        if Platform.POLYMARKET in targets:
            tasks.append(
                asyncio.ensure_future(self._get_polymarket_events(limit=limit)),
            )
        if Platform.KALSHI in targets:
            tasks.append(
                asyncio.ensure_future(self._get_kalshi_events(limit=limit)),
            )

        results = await asyncio.gather(*tasks, return_exceptions=True)

        combined: list[NormalizedEvent] = []
        for result in results:
            if isinstance(result, BaseException):
                continue
            combined.extend(result)

        combined.sort(key=lambda e: e.volume, reverse=True)
        return combined

    async def get_event(
        self,
        platform: Platform,
        event_id: str,
        *,
        with_markets: bool = True,
    ) -> NormalizedEvent:
        """Fetch a single event by its platform-native identifier.

        Args:
            platform: Which platform to query.
            event_id: Polymarket numeric id or Kalshi event_ticker.
            with_markets: Include nested markets (Kalshi only).

        Returns:
            A single ``NormalizedEvent``.

        Raises:
            httpx.HTTPStatusError: If the upstream API returns an error.
        """
        if platform == Platform.KALSHI:
            raw = await self._kalshi_client.get_event(
                event_id, with_nested_markets=with_markets,
            )
            event_data: dict[str, Any] = raw.get("event", raw)
            if with_markets and "markets" in raw and "markets" not in event_data:
                event_data["markets"] = raw["markets"]
            return self._kalshi_adapter.normalize_event(event_data)
        raw = await self._polymarket_client.get_event(event_id)
        return self._polymarket_adapter.normalize_event(raw)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _get_polymarket_markets(
        self, *, limit: int = 100,
    ) -> list[NormalizedMarket]:
        raw = await self._polymarket_client.get_markets(limit=limit)
        return self._polymarket_adapter.normalize_markets(cast("list[object]", raw))

    async def _get_polymarket_events(
        self, *, limit: int = 100,
    ) -> list[NormalizedEvent]:
        raw = await self._polymarket_client.get_events(limit=limit)
        return self._polymarket_adapter.normalize_events(cast("list[object]", raw))

    async def _get_kalshi_markets(
        self, *, limit: int = 100,
    ) -> list[NormalizedMarket]:
        raw = await self._kalshi_client.get_markets(limit=limit)
        return self._kalshi_adapter.normalize_markets(raw)

    async def _get_kalshi_events(
        self, *, limit: int = 100,
    ) -> list[NormalizedEvent]:
        raw = await self._kalshi_client.get_events(limit=limit)
        return self._kalshi_adapter.normalize_events(raw)
