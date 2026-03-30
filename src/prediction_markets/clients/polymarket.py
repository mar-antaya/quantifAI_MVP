"""Async client for the Polymarket Gamma API.

Returns raw dicts that can be fed into PolymarketAdapter for normalization.
Demonstrates the bare-array response pattern (no envelope wrapping).
"""

from __future__ import annotations

from typing import Any

import httpx

BASE_URL = "https://gamma-api.polymarket.com"


class PolymarketClient:
    """Thin async wrapper around the Polymarket Gamma API."""

    def __init__(self, base_url: str = BASE_URL, timeout: float = 30.0) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout

    async def get_markets(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        active: bool | None = None,
        closed: bool | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch markets. Returns a bare JSON array (no envelope)."""
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if active is not None:
            params["active"] = str(active).lower()
        if closed is not None:
            params["closed"] = str(closed).lower()

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(f"{self._base_url}/markets", params=params)
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]

    async def get_market(self, market_id: int | str) -> dict[str, Any]:
        """Fetch a single market by ID. Returns a bare JSON object."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(f"{self._base_url}/markets/{market_id}")
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]

    async def get_events(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        active: bool | None = None,
    ) -> list[dict[str, Any]]:
        """Fetch events. Returns a bare JSON array (no envelope)."""
        params: dict[str, Any] = {"limit": limit, "offset": offset}
        if active is not None:
            params["active"] = str(active).lower()

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(f"{self._base_url}/events", params=params)
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]

    async def get_event(self, event_id: int | str) -> dict[str, Any]:
        """Fetch a single event by ID. Returns a bare JSON object."""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            resp = await client.get(f"{self._base_url}/events/{event_id}")
            resp.raise_for_status()
            return resp.json()  # type: ignore[no-any-return]
