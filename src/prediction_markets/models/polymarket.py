"""Raw Pydantic models matching the Polymarket Gamma API response shapes.

These models capture the actual API response structure — camelCase fields,
JSON-encoded strings for outcomes/prices, string-typed numerics, etc.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class PolymarketMarket(BaseModel):
    """Raw Polymarket market response (GET /markets, GET /markets/{id}).

    Notable quirks captured here:
    - `outcomes` and `outcomePrices` are JSON-encoded strings, not arrays
    - `volume` and `liquidity` are strings, not numbers
    - `clobTokenIds` is a JSON-encoded string
    - Uses camelCase throughout
    """

    id: str
    question: str | None = None
    condition_id: str | None = Field(default=None, alias="conditionId")
    slug: str | None = None
    description: str | None = None
    resolution_source: str | None = Field(default=None, alias="resolutionSource")
    end_date: datetime | None = Field(default=None, alias="endDate")
    start_date: datetime | None = Field(default=None, alias="startDate")
    category: str | None = None
    image: str | None = None

    # These are JSON-encoded strings in the raw response
    outcomes: str | None = None
    outcome_prices: str | None = Field(default=None, alias="outcomePrices")
    clob_token_ids: str | None = Field(default=None, alias="clobTokenIds")

    # String-typed numerics
    volume: str | None = None
    liquidity: str | None = None
    fee: str | None = None

    # Numeric versions of the above
    volume_num: float | None = Field(default=None, alias="volumeNum")
    liquidity_num: float | None = Field(default=None, alias="liquidityNum")
    open_interest: float | None = Field(default=None, alias="openInterest")

    # Time-windowed volumes
    volume_24hr: float | None = Field(default=None, alias="volume24hr")
    volume_1wk: float | None = Field(default=None, alias="volume1wk")
    volume_1mo: float | None = Field(default=None, alias="volume1mo")

    # Status booleans (Kalshi uses a single enum instead)
    active: bool | None = None
    closed: bool | None = None
    archived: bool | None = None
    new: bool | None = None
    featured: bool | None = None
    restricted: bool | None = None

    # Order book settings
    enable_order_book: bool | None = Field(default=None, alias="enableOrderBook")
    order_price_min_tick_size: float | None = Field(default=None, alias="orderPriceMinTickSize")
    accepting_orders: bool | None = Field(default=None, alias="acceptingOrders")

    # Timestamps
    created_at: datetime | None = Field(default=None, alias="createdAt")
    updated_at: datetime | None = Field(default=None, alias="updatedAt")
    closed_time: str | None = Field(default=None, alias="closedTime")

    # Resolution
    resolved_by: str | None = Field(default=None, alias="resolvedBy")
    uma_resolution_status: str | None = Field(default=None, alias="umaResolutionStatus")
    automatically_resolved: bool | None = Field(default=None, alias="automaticallyResolved")

    # Neg risk (multi-outcome)
    neg_risk: bool | None = Field(default=None, alias="negRisk")

    # Market maker
    market_maker_address: str | None = Field(default=None, alias="marketMakerAddress")

    model_config = {"populate_by_name": True}


class PolymarketEvent(BaseModel):
    """Raw Polymarket event response (GET /events, GET /events/{id}).

    Events group related markets. Uses camelCase. Contains nested markets.
    """

    id: str
    ticker: str | None = None
    slug: str | None = None
    title: str | None = None
    subtitle: str | None = None
    description: str | None = None
    resolution_source: str | None = Field(default=None, alias="resolutionSource")
    start_date: datetime | None = Field(default=None, alias="startDate")
    creation_date: datetime | None = Field(default=None, alias="creationDate")
    end_date: datetime | None = Field(default=None, alias="endDate")
    image: str | None = None
    category: str | None = None
    subcategory: str | None = None

    # Status booleans
    active: bool | None = None
    closed: bool | None = None
    archived: bool | None = None
    featured: bool | None = None
    restricted: bool | None = None

    # Numerics
    liquidity: float | None = None
    volume: float | None = None
    open_interest: float | None = Field(default=None, alias="openInterest")
    volume_24hr: float | None = Field(default=None, alias="volume24hr")

    # Nested markets
    markets: list[PolymarketMarket] = Field(default_factory=list)

    # Neg risk
    neg_risk: bool | None = Field(default=None, alias="negRisk")

    # Series
    series_slug: str | None = Field(default=None, alias="seriesSlug")

    # Timestamps
    created_at: datetime | None = Field(default=None, alias="createdAt")
    updated_at: datetime | None = Field(default=None, alias="updatedAt")
    closed_time: datetime | None = Field(default=None, alias="closedTime")

    # Comments
    comments_enabled: bool | None = Field(default=None, alias="commentsEnabled")
    comment_count: int | None = Field(default=None, alias="commentCount")

    model_config = {"populate_by_name": True}
