"""Async client for the Kalshi Trade API v2.

Returns raw dicts that can be fed into KalshiAdapter for normalization.
Demonstrates the cursor-wrapped envelope response pattern.
"""

from __future__ import annotations

from typing import Any

import httpx

BASE_URL = "https://api.elections.kalshi.com/trade-api/v2"


class KalshiClient:
    """Thin async wrapper around the Kalshi Trade API v2."""

    def __init__(self, base_url: str = BASE_URL, timeout: float = 30.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    async def get_markets(
        self,
        *,
        limit: int = 100,
        cursor: str = "",
        event_ticker: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        """Fetch markets. Returns wrapped envelope: {"markets": [...], "cursor": "..."}."""
        params: dict[str, Any] = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        if event_ticker:
            params["event_ticker"] = event_ticker
        if status:
            params["status"] = status

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(f"{self._base_url}/markets", params=params)
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]

    async def get_market(self, ticker: str) -> dict[str, Any]:
        """Fetch a single market by ticker. Returns {"market": {...}}."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(f"{self._base_url}/markets/{ticker}")
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]

    async def get_events(
        self,
        *,
        limit: int = 100,
        cursor: str = "",
        series_ticker: str | None = None,
    ) -> dict[str, Any]:
        """Fetch events. Returns wrapped envelope: {"events": [...], "cursor": "..."}."""
        params: dict[str, Any] = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        if series_ticker:
            params["series_ticker"] = series_ticker

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(f"{self._base_url}/events", params=params)
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]

    async def get_event(
        self,
        event_ticker: str,
        *,
        with_nested_markets: bool = False,
    ) -> dict[str, Any]:
        """Fetch a single event. Returns {"event": {...}, "markets": [...]}."""
        params: dict[str, Any] = {}
        if with_nested_markets:
            params["with_nested_markets"] = "true"

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(
                f"{self._base_url}/events/{event_ticker}",
                params=params,
            )
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]
