# Polymarket vs Kalshi API Response Shape Inconsistencies

## Overview

After reading both API docs, the following inconsistencies were identified between
Polymarket (Gamma API) and Kalshi (Trade API v2) response shapes. These
inconsistencies motivate the Pydantic normalization layer.

---

## 1. Naming Convention

| Polymarket | Kalshi |
|------------|--------|
| camelCase (`startDate`, `endDate`, `outcomePrices`) | snake_case (`open_time`, `close_time`, `last_price_dollars`) |

## 2. Identifier Scheme

| Polymarket | Kalshi |
|------------|--------|
| Numeric `id` (string-encoded integer) | Ticker string (`event_ticker`, `ticker`) |
| Also has `slug` and `conditionId` | Also has `series_ticker` |

## 3. Market Title / Question

| Polymarket | Kalshi |
|------------|--------|
| `question` field | `title` / `subtitle` fields |
| Single question string | Separate `yes_sub_title` / `no_sub_title` |

## 4. Outcome Representation

| Polymarket | Kalshi |
|------------|--------|
| `outcomes`: JSON-encoded string `'["Yes","No"]'` | Implicit binary yes/no |
| `outcomePrices`: JSON-encoded string `'["0.65","0.35"]'` | Explicit fields: `yes_bid`, `yes_ask`, `no_bid`, `no_ask` |
| Prices as decimals 0.0–1.0 | Prices in cents (0–100) AND dollar strings (`"0.6500"`) |

## 5. Volume & Liquidity Types

| Polymarket | Kalshi |
|------------|--------|
| `volume`: string (e.g., `"1234567"`) | `volume`: integer (contract count) |
| `volumeNum`: number | `volume_24h`: integer |
| `liquidity`: string | `liquidity`: integer (cents) |
| `liquidityNum`: number | `liquidity_dollars`: string |

## 6. Status Representation

| Polymarket | Kalshi |
|------------|--------|
| Separate booleans: `active`, `closed`, `archived` | Single enum: `status` ∈ {`unopened`, `open`, `closed`, `settled`} |

## 7. Date / Time Fields

| Polymarket | Kalshi |
|------------|--------|
| `startDate`, `endDate` (ISO 8601 strings) | `open_time`, `close_time`, `expiration_time` (ISO 8601 strings) |
| Also `startDateIso`, `endDateIso` duplicates | `created_time`, `updated_time` |
| `createdAt`, `updatedAt` | No equivalent camelCase aliases |

## 8. Pagination

| Polymarket | Kalshi |
|------------|--------|
| Offset-based: `limit` + `offset` params | Cursor-based: `limit` + `cursor` params |
| Response: bare JSON array | Response: `{"events": [...], "cursor": "..."}` |

## 9. Response Envelope

| Polymarket | Kalshi |
|------------|--------|
| List endpoints return bare arrays `[{...}, ...]` | List endpoints wrap: `{"events": [...], "cursor": "..."}` |
| Single endpoints return bare object `{...}` | Single endpoints wrap: `{"event": {...}, "markets": [...]}` |

## 10. Event ↔ Market Relationship

| Polymarket | Kalshi |
|------------|--------|
| Event contains `markets` array inline | Event optionally contains `markets` (via `with_nested_markets`) |
| Markets reference events via nested `events` array | Markets reference events via `event_ticker` string |

## 11. Price Precision

| Polymarket | Kalshi |
|------------|--------|
| Decimal probability 0.0–1.0 | Cents 0–100 (integer) or dollar string `"0.6500"` |
| No explicit tick size enforcement in response | `tick_size` field in cents |

## 12. Resolution / Settlement

| Polymarket | Kalshi |
|------------|--------|
| `resolutionSource` (URL string) | `rules_primary`, `rules_secondary` (text) |
| `umaResolutionStatus` | `result` ∈ {`yes`, `no`, `scalar`, ``} |
| `resolvedBy` | `settlement_value`, `settlement_value_dollars` |
