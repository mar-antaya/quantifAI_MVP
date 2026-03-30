"""Unified normalized models that abstract over Polymarket and Kalshi response shapes."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field


class Platform(StrEnum):
    """Source prediction market platform."""

    POLYMARKET = "polymarket"
    KALSHI = "kalshi"


class MarketStatus(StrEnum):
    """Normalized market lifecycle status.

    Polymarket uses separate booleans (active, closed, archived).
    Kalshi uses a single enum (unopened, open, closed, settled).
    We unify into a single enum.
    """

    UNKNOWN = "unknown"
    UPCOMING = "upcoming"  # Kalshi: unopened; Polymarket: not active & not closed
    ACTIVE = "active"  # Kalshi: open; Polymarket: active=True & closed=False
    CLOSED = "closed"  # Kalshi: closed; Polymarket: closed=True
    SETTLED = "settled"  # Kalshi: settled; Polymarket: archived=True or resolved


class Outcome(BaseModel):
    """A single outcome within a market (e.g., Yes or No).

    Polymarket encodes outcomes as JSON strings: '["Yes","No"]' with
    prices in '["0.65","0.35"]'. Kalshi uses explicit yes_bid/yes_ask
    fields with prices in cents (0-100) or dollar strings.

    This model normalizes both into a consistent shape with decimal
    probabilities in [0, 1].
    """

    name: str = Field(description="Outcome label, e.g. 'Yes', 'No', 'Trump', 'Biden'")
    price: Decimal = Field(
        description="Current price / implied probability as a decimal in [0, 1]"
    )
    price_bid: Decimal | None = Field(
        default=None,
        description="Best bid price as decimal in [0, 1] (None if unavailable)",
    )
    price_ask: Decimal | None = Field(
        default=None,
        description="Best ask price as decimal in [0, 1] (None if unavailable)",
    )


class NormalizedMarket(BaseModel):
    """Unified market model that normalizes across Polymarket and Kalshi.

    Key normalizations applied:
    - Identifier: platform-specific id/ticker → `platform_id` + `platform`
    - Title: Polymarket `question` / Kalshi `title` → `question`
    - Status: Polymarket booleans / Kalshi enum → `MarketStatus` enum
    - Outcomes: JSON strings / explicit fields → list of `Outcome` objects
    - Volume: string or int → `Decimal`
    - Dates: various field names → `open_time`, `close_time`
    - Prices: cents or decimals → always decimal [0, 1]
    """

    platform: Platform
    platform_id: str = Field(
        description="Native identifier: Polymarket numeric id or Kalshi ticker"
    )
    event_id: str | None = Field(
        default=None,
        description="Parent event identifier (Polymarket event id or Kalshi event_ticker)",
    )
    slug: str | None = Field(
        default=None,
        description="URL-friendly slug (Polymarket only; Kalshi uses tickers)",
    )
    question: str = Field(
        description="Market question text (Polymarket: question, Kalshi: title)"
    )
    description: str | None = Field(
        default=None,
        description="Longer description or subtitle",
    )
    category: str | None = Field(default=None)
    status: MarketStatus = Field(default=MarketStatus.UNKNOWN)
    outcomes: list[Outcome] = Field(
        default_factory=list,
        description="Normalized outcomes with prices as decimals [0, 1]",
    )
    volume: Decimal = Field(
        default=Decimal("0"),
        description="Total traded volume (normalized to a common decimal representation)",
    )
    volume_24h: Decimal = Field(
        default=Decimal("0"),
        description="24-hour traded volume",
    )
    liquidity: Decimal = Field(
        default=Decimal("0"),
        description="Current liquidity available",
    )
    open_interest: Decimal = Field(
        default=Decimal("0"),
        description="Open interest (contracts outstanding)",
    )
    open_time: datetime | None = Field(
        default=None,
        description="When the market opened/starts (Polymarket: startDate, Kalshi: open_time)",
    )
    close_time: datetime | None = Field(
        default=None,
        description="When the market closes (Polymarket: endDate, Kalshi: close_time)",
    )
    created_at: datetime | None = Field(default=None)
    updated_at: datetime | None = Field(default=None)
    resolution_source: str | None = Field(
        default=None,
        description="Resolution source (Polymarket: resolutionSource URL, Kalshi: rules_primary)",
    )
    result: str | None = Field(
        default=None,
        description="Settlement result if resolved (Kalshi: yes/no/scalar, Polymarket: resolvedBy)",
    )
    url: str | None = Field(
        default=None,
        description="Direct URL to the market on the platform",
    )
    raw: dict[str, object] | None = Field(
        default=None,
        description="Original raw response dict for passthrough access",
        exclude=True,
    )


class NormalizedEvent(BaseModel):
    """Unified event model that normalizes across Polymarket and Kalshi.

    Key normalizations applied:
    - Identifier: Polymarket numeric id → `platform_id`; Kalshi `event_ticker` → `platform_id`
    - Title: both use `title` but Kalshi adds `sub_title`
    - Markets: both nest markets, but Kalshi optionally separates them
    - Volume: Polymarket number, Kalshi derived from nested markets
    - Category: Polymarket `category`, Kalshi `category`
    """

    platform: Platform
    platform_id: str = Field(
        description="Native identifier: Polymarket numeric id or Kalshi event_ticker"
    )
    slug: str | None = Field(default=None)
    title: str = Field(description="Event title")
    description: str | None = Field(default=None)
    category: str | None = Field(default=None)
    volume: Decimal = Field(default=Decimal("0"))
    liquidity: Decimal = Field(default=Decimal("0"))
    open_interest: Decimal = Field(default=Decimal("0"))
    markets: list[NormalizedMarket] = Field(default_factory=list)
    series_ticker: str | None = Field(
        default=None,
        description="Series grouping (Kalshi: series_ticker, Polymarket: seriesSlug)",
    )
    mutually_exclusive: bool | None = Field(
        default=None,
        description="Whether outcomes are mutually exclusive (Kalshi only)",
    )
    start_time: datetime | None = Field(default=None)
    end_time: datetime | None = Field(default=None)
    created_at: datetime | None = Field(default=None)
    updated_at: datetime | None = Field(default=None)
    url: str | None = Field(default=None)
    raw: dict[str, object] | None = Field(
        default=None,
        description="Original raw response dict for passthrough access",
        exclude=True,
    )
