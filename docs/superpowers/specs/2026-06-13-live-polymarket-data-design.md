# Live Polymarket Data Design

## Goal

Replace the dashboard's deterministic mock market and news data with live public data while keeping the current FastAPI API, in-memory repository, signal engine, paper portfolio, and frontend payload shape intact.

The first implementation uses live data as the preferred source and seed data as a fallback. It does not add wallet trading, paid data feeds, persistent storage, or a football prediction model.

## Data Sources

Polymarket market data comes from public Polymarket endpoints:

- Gamma markets or events for market discovery and metadata.
- CLOB market/order-book data for live prices where token IDs are available.

News context comes from public RSS or feed-style sources that can be fetched without authentication. The first implementation should use conservative summaries from item titles/descriptions and attach them to teams, matches, or markets by keyword matching.

## Architecture

Add provider classes behind the existing repository boundary:

- `PolymarketDataProvider` fetches live World Cup-related markets, normalizes them into `Market` and `PriceSnapshot`, and skips unsupported or malformed entries.
- `NewsDataProvider` fetches lightweight football news items and normalizes them into `NewsItem`.
- `refresh_live_data` orchestrates both providers and replaces repository data only after a valid batch is built.

The existing `InMemoryRepository` remains the app's serving store. `build_seed_repository()` remains the deterministic test and fallback source.

## Refresh Behavior

On application startup, the service loads seed data so the dashboard always has a usable shape.

When `/api/refresh` is called:

1. Fetch live market data.
2. Fetch live news context.
3. Validate that at least one live market and one price snapshot were normalized.
4. Replace the repository's markets and snapshots with live data.
5. Replace news only when live news exists.
6. Return refresh metadata including mode, counts, and any non-fatal warnings.

If live refresh fails, the service keeps the existing repository contents and returns a degraded status. It must not clear the dashboard to an empty state because of a network or schema issue.

## Mapping Rules

World Cup market discovery should be conservative:

- Include markets whose question/title/event/slug contains World Cup, FIFA, 2026 World Cup, or recognizable team names.
- Prefer active/open markets.
- Exclude markets without outcomes or usable token IDs.

Market status maps to the existing `MarketStatus` values:

- Open and active markets become `open`.
- Closed markets become `closed`.
- Resolved markets become `resolved`.
- Markets with incomplete price data become `stale` only when still useful for display.

Team and match links are best-effort. If no reliable link is found, the market remains visible with empty related IDs and lower context confidence.

## Error Handling

Provider errors are contained at the refresh boundary. The API returns a structured refresh result instead of raising a 500 for normal external-data failures.

Malformed individual markets or feed items are skipped and counted as warnings. A completely unusable live market batch causes the refresh to keep existing data.

## Testing

Tests should not call live external APIs. Use `httpx.MockTransport` or injected clients with representative Polymarket and RSS payloads.

Coverage should include:

- Polymarket payload normalization into current domain models.
- Price snapshot calculation from best bid/ask, last price, or outcome prices.
- News feed normalization and keyword attachment.
- Refresh success replacing market data.
- Refresh failure preserving existing seed data.
- `/api/refresh` returning refresh metadata.

## Open Assumption

The request's "咨询数据" is implemented as "资讯数据": lightweight public news/context data. If later this means advisory analysis, odds-model recommendations, or a paid provider, that should be added as a separate provider after this data-source replacement lands.
