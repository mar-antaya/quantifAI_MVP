"""Raw Pydantic models matching the Kalshi Trade API v2 response shapes.

These models capture the actual API response structure — snake_case fields,
prices in both cent integers and dollar strings, cursor-based pagination,
wrapped response envelopes, etc.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class KalshiMarket(BaseModel):
    """Raw Kalshi market response (GET /markets, GET /markets/{ticker}).

    Notable quirks captured here:
    - Prices come as BOTH integer cents AND fixed-point dollar strings
    - `volume` and `volume_24h` are integers (contract counts)
    - Status is a single enum string, not separate booleans
    - Uses snake_case throughout
    - `title` is deprecated in favor of `yes_sub_title` / `no_sub_title`
    """

    ticker: str
    event_ticker: str
    market_type: str = ""  # "binary" or "scalar"
    title: str = ""  # Deprecated but still present
    subtitle: str = ""
    yes_sub_title: str = ""
    no_sub_title: str = ""

    # Timestamps (ISO 8601)
    created_time: datetime | None = None
    updated_time: datetime | None = None
    open_time: datetime | None = None
    close_time: datetime | None = None
    expiration_time: datetime | None = None
    latest_expiration_time: datetime | None = None
    expected_expiration_time: datetime | None = None
    settlement_timer_seconds: int = 0

    # Status as enum string (Polymarket uses separate booleans)
    status: str = ""  # unopened, open, closed, settled, etc.

    # Price fields — dollar strings (e.g., "0.6500")
    yes_bid_dollars: str | None = None
    yes_ask_dollars: str | None = None
    no_bid_dollars: str | None = None
    no_ask_dollars: str | None = None
    last_price_dollars: str | None = None
    previous_yes_bid_dollars: str | None = None
    previous_yes_ask_dollars: str | None = None
    previous_price_dollars: str | None = None
    notional_value_dollars: str | None = None
    liquidity_dollars: str | None = None
    settlement_value_dollars: str | None = None

    # Price fields — integer cents (0-100) — DEPRECATED but still present
    yes_bid: int | None = None
    yes_ask: int | None = None
    no_bid: int | None = None
    no_ask: int | None = None
    last_price: int | None = None
    previous_yes_bid: int | None = None
    previous_yes_ask: int | None = None
    previous_price: int | None = None
    notional_value: int | None = None
    tick_size: int | None = None
    liquidity: int | None = None

    # Size fields — fixed-point count strings
    yes_bid_size_fp: str | None = None
    yes_ask_size_fp: str | None = None
    volume_fp: str | None = None
    volume_24h_fp: str | None = None
    open_interest_fp: str | None = None

    # Volume as integers (contract counts)
    volume: int | None = None
    volume_24h: int | None = None
    open_interest: int | None = None

    # Resolution
    result: str = ""  # "yes", "no", "scalar", ""
    can_close_early: bool = False
    expiration_value: str = ""
    rules_primary: str = ""
    rules_secondary: str = ""
    settlement_value: int | None = None

    # Category
    category: str = ""
    risk_limit_cents: int | None = None

    # Price structure
    response_price_units: str = ""
    fractional_trading_enabled: bool = False
    price_level_structure: str | None = None

    model_config = {"populate_by_name": True}


class KalshiEvent(BaseModel):
    """Raw Kalshi event response (GET /events, GET /events/{event_ticker}).

    Events group related markets. Uses snake_case. Contains nested markets
    only when `with_nested_markets=true`.
    """

    event_ticker: str
    title: str = ""
    sub_title: str = ""
    category: str = ""
    series_ticker: str = ""
    mutually_exclusive: bool = False
    collateral_return_type: str = ""
    strike_date: str | None = None
    strike_period: str = ""
    price_level_structure: str | None = None

    # Nested markets (optional based on query param)
    markets: list[KalshiMarket] = Field(default_factory=list)

    # Broker availability
    available_on_brokers: bool = False

    model_config = {"populate_by_name": True}


class KalshiGetEventsResponse(BaseModel):
    """Wrapped response envelope for GET /events.

    Kalshi wraps list responses: {"events": [...], "cursor": "..."}.
    Polymarket returns bare arrays. This model captures the envelope.
    """

    events: list[KalshiEvent] = Field(default_factory=list)
    cursor: str = ""


class KalshiGetEventResponse(BaseModel):
    """Wrapped response envelope for GET /events/{event_ticker}.

    Returns event with markets optionally nested or as separate top-level field.
    """

    event: KalshiEvent
    markets: list[KalshiMarket] = Field(default_factory=list)


class KalshiGetMarketsResponse(BaseModel):
    """Wrapped response envelope for GET /markets."""

    markets: list[KalshiMarket] = Field(default_factory=list)
    cursor: str = ""


class KalshiGetMarketResponse(BaseModel):
    """Wrapped response envelope for GET /markets/{ticker}."""

    market: KalshiMarket
