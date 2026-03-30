"""Abstract base adapter for normalizing prediction market API responses."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, TypeVar

if TYPE_CHECKING:
    from prediction_markets.models.normalized import NormalizedEvent, NormalizedMarket

RawMarket = TypeVar("RawMarket")
RawEvent = TypeVar("RawEvent")


class MarketAdapter(ABC):
    """Base class for adapters that convert raw API responses to normalized models.

    Each platform (Polymarket, Kalshi) implements this interface to handle
    its own quirks: camelCase vs snake_case, JSON strings vs typed fields,
    cents vs decimals, booleans vs enums, bare arrays vs wrapped envelopes.
    """

    @abstractmethod
    def normalize_market(self, raw: dict[str, object]) -> NormalizedMarket:
        """Convert a raw market response dict into a NormalizedMarket."""

    @abstractmethod
    def normalize_event(self, raw: dict[str, object]) -> NormalizedEvent:
        """Convert a raw event response dict into a NormalizedEvent."""

    @abstractmethod
    def normalize_markets(
        self, raw_response: dict[str, object] | list[object],
    ) -> list[NormalizedMarket]:
        """Convert a raw list-markets response into normalized markets.

        Handles the difference between Polymarket (bare array) and
        Kalshi (wrapped envelope with cursor).
        """

    @abstractmethod
    def normalize_events(
        self, raw_response: dict[str, object] | list[object],
    ) -> list[NormalizedEvent]:
        """Convert a raw list-events response into normalized events."""
