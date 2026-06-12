# Polymarket World Cup Assistant Design

Date: 2026-06-12

## Summary

The first version is a local Polymarket World Cup semi-automated trading assistant. It is a personal decision workstation, not an automated trading bot and not a full football prediction model.

The app helps answer three questions in one place:

- What World Cup markets look interesting right now?
- How would a trade affect my paper portfolio and risk?
- What match schedule, tournament progress, and lightweight news context matter for the decision?

The default mode is paper trading. The system can generate simulated orders, update simulated positions, and show risk impact. Real order preparation is a future extension behind the same order-drafting boundary; automatic trading is out of scope for the first version.

## Goals

- Provide a local personal dashboard for World Cup-related Polymarket trading decisions.
- Put opportunity discovery, portfolio risk, and World Cup context into one three-column workspace.
- Use Polymarket market data as the primary data source.
- Use schedule, match state, team context, and lightweight news as supporting context.
- Generate conservative, explainable opportunity signals instead of opaque predictions.
- Enforce hard paper-trading risk limits before any simulated execution.
- Preserve clean module boundaries so later versions can add real confirmed order generation.

## Non-Goals

- No automatic live trading.
- No default wallet-connected execution in the first version.
- No multi-user product, subscriptions, account permissions, or tenant isolation.
- No claim that the system can reliably predict football outcomes.
- No complex first-version football model such as full xG, Elo, player-level injury modeling, or simulation engine.
- No cloud deployment requirement in the first version.

## Product Shape

The first version is a local web application backed by a local service and local database.

The main screen is a three-column dashboard:

- Left: World Cup progress, match schedule, match status, and lightweight news context.
- Center: Opportunity radar and opportunity detail flow.
- Right: Paper portfolio, bankroll, exposure, risk alerts, and stress scenario summary.

The center column is the primary action path, but the three columns are designed to work together. Selecting a match or team on the left filters opportunities in the center and updates relevant exposure on the right. Selecting an opportunity in the center shows the portfolio impact and risk checks on the right.

## Architecture

The system is split into six modules.

### Market Ingestion

Market Ingestion fetches Polymarket World Cup-related markets, prices, liquidity, order book summaries, and market status.

Responsibilities:

- Discover and refresh relevant World Cup markets.
- Store market metadata.
- Store price snapshots with timestamps.
- Mark markets as open, closed, resolved, or stale where data allows.

It does not make trading recommendations and does not enforce risk.

### World Cup Context

World Cup Context manages tournament structure, matches, teams, stages, match status, and lightweight news summaries.

Responsibilities:

- Store teams, matches, stages, and schedule state.
- Attach lightweight news items to teams, matches, or markets.
- Map football context to related Polymarket markets where possible.
- Provide filters and tags for the dashboard and signal engine.

It does not override market data and does not generate standalone buy or sell decisions.

### Signal Engine

Signal Engine produces explainable opportunity candidates.

Responsibilities:

- Evaluate market structure signals.
- Evaluate related-market inconsistency signals.
- Apply liquidity and execution filters.
- Add lightweight context labels.
- Rank opportunities by estimated edge, liquidity, risk, and timing.

It outputs opportunity objects with evidence and data timestamps. It does not mutate the portfolio and does not bypass risk rules.

### Portfolio & Risk

Portfolio & Risk manages paper trading state and risk checks.

Responsibilities:

- Store bankroll configuration.
- Store paper orders and paper positions.
- Calculate position value, cost basis, maximum loss, and exposure.
- Enforce risk rules before simulated execution.
- Produce before-and-after risk reports for proposed paper orders.
- Calculate lightweight stress scenarios.

It does not decide whether a market is attractive; it only decides whether a proposed paper order is allowed and how it changes portfolio risk.

### Order Drafting

Order Drafting converts an opportunity into a paper order draft.

Responsibilities:

- Build a paper order with side, price, size, source opportunity, and price snapshot timestamp.
- Validate that the market is open and the snapshot is fresh enough.
- Call Portfolio & Risk for risk approval.
- Record simulated execution in paper mode.

The module should use an abstract order shape that can later support real confirmed order generation. Real wallet signing and automatic submission are out of scope for the first version.

### Dashboard UI

Dashboard UI presents the three-column workstation and main user workflows.

Responsibilities:

- Show match schedule, tournament stage, and context summaries.
- Show opportunity radar with sorting and filtering.
- Show opportunity details with signal evidence and market data.
- Show paper portfolio, exposure, risk alerts, and stress scenarios.
- Show simulated trade impact before paper execution.
- Prevent simulated execution when data is stale or risk checks fail.

The UI should not contain strategy calculations directly. It consumes module outputs from the local backend.

## Data Flow

The normal data flow is:

```text
Polymarket data + World Cup context
  -> Market Ingestion / World Cup Context
  -> Signal Engine
  -> Opportunity
  -> Order Drafting
  -> Portfolio & Risk
  -> PaperOrder / PaperPosition / RiskReport
  -> Dashboard UI
```

The UI can request manual refreshes. Background refresh updates market and context data. Before a paper order is executed, the system checks snapshot freshness, market status, and risk rules.

## Core Data Model

### Market

Represents a Polymarket market.

Key fields:

- `id`
- `title`
- `event`
- `outcomes`
- `closeTime`
- `volume`
- `liquidity`
- `status`
- `worldCupTags`
- `relatedMatchIds`
- `relatedTeamIds`

### PriceSnapshot

Represents a timestamped market price view.

Key fields:

- `marketId`
- `capturedAt`
- `bid`
- `ask`
- `mid`
- `spread`
- `orderBookSummary`
- `source`

### Team, Match, TournamentStage

Represent World Cup context.

Key fields:

- Teams: `id`, `name`, `group`, `aliases`
- Matches: `id`, `stageId`, `homeTeamId`, `awayTeamId`, `startTime`, `status`, `score`
- Stages: `id`, `name`, `startTime`, `endTime`, `status`

### NewsItem

Represents lightweight context.

Key fields:

- `id`
- `source`
- `publishedAt`
- `summary`
- `relatedTeamIds`
- `relatedMatchIds`
- `relatedMarketIds`
- `impactTags`
- `confidence`

### Opportunity

Represents a candidate trade idea.

Key fields:

- `id`
- `marketId`
- `outcomeId`
- `side`
- `signalTypes`
- `currentPrice`
- `referenceRange`
- `edgeScore`
- `liquidityScore`
- `riskFlags`
- `contextTags`
- `evidence`
- `dataCapturedAt`

### PaperOrder

Represents a simulated order draft or execution.

Key fields:

- `id`
- `opportunityId`
- `marketId`
- `outcomeId`
- `side`
- `price`
- `size`
- `maxLoss`
- `status`
- `createdAt`
- `priceSnapshotAt`
- `riskReportId`

### PaperPosition

Represents simulated holdings.

Key fields:

- `marketId`
- `outcomeId`
- `quantity`
- `costBasis`
- `currentValue`
- `maxLoss`
- `realizedPnl`
- `unrealizedPnl`

### RiskRule and RiskReport

Represent risk settings and risk check output.

Risk rules include:

- Total bankroll.
- Maximum loss per order.
- Maximum investment per market.
- Maximum exposure per match.
- Maximum exposure per team or outcome path.

Risk reports include:

- Whether the proposed order is allowed.
- Which rules pass or fail.
- Current exposure.
- Projected exposure after the order.
- Relevant stress scenario changes.

## Signal Design

The first version uses three signal families.

### Market Structure Signals

These look for explainable prediction-market structure opportunities.

Examples:

- Mutually exclusive outcomes imply a total probability meaningfully above or below 100%.
- Different markets tied to the same event imply inconsistent probabilities.
- A market nearing close or resolution has stale-looking prices compared with related markets.

### Liquidity and Execution Signals

These prevent weak or untradable opportunities from ranking highly.

Examples:

- Bid/ask spread is within configured limits.
- Order book depth is sufficient for the suggested paper order size.
- Recent volume is high enough.
- The market is open and not near a problematic resolution edge case.

### Lightweight Context Signals

These add context but do not make standalone predictions.

Examples:

- Match is approaching.
- A team has a relevant news item.
- A tournament stage changed.
- A market is close to resolution.

Context signals can affect ranking and warnings. They should not be treated as strong model probability estimates in the first version.

## Risk Design

Risk control is based on hard limits plus lightweight stress scenarios.

Hard limits:

- Total paper bankroll.
- Maximum loss per paper order.
- Maximum investment per market.
- Maximum exposure per match.
- Maximum exposure per team or outcome path.

Stress scenarios:

- A selected popular team wins the tournament.
- A selected popular team is eliminated.
- A selected match resolves as home win, draw, or away win where applicable.
- A selected group or stage path resolves in a way that affects multiple related markets.

Stress scenarios are approximate summaries for decision support. They are not a replacement for rule-based blocking.

## Refresh Strategy

The first version uses mixed refresh.

- Background refresh updates core market data and World Cup context while the local service is running.
- Users can manually refresh the whole dashboard or a specific module.
- Every opportunity displays the timestamp of the data used to generate it.
- Before paper execution, the system checks whether the price snapshot is fresh enough.
- If the snapshot is stale, the system blocks execution and asks for refresh.

## Error Handling

- If a data source fails, keep the last successful data and mark it as stale.
- If a signal is based on stale data, show the stale timestamp and prevent execution.
- If risk checks fail, block simulated execution and show exact failed rules.
- If football context cannot be mapped to a Polymarket market, keep the market usable and reduce only the context confidence.
- All paper orders record their creation-time price snapshot for later review.

## Main Workflows

### Daily Review

1. User opens the local dashboard.
2. Background refresh updates market and context data.
3. User scans the center opportunity radar.
4. User uses the left schedule/context column to filter by match, team, or stage.
5. User monitors the right portfolio and risk column while reviewing ideas.

### Opportunity Review

1. User selects an opportunity.
2. The UI shows signal evidence, price snapshot, related markets, and context tags.
3. The right column shows current and projected exposure.
4. The user chooses whether to create a paper order.

### Paper Execution

1. User clicks simulated execution.
2. Order Drafting checks market status and snapshot freshness.
3. Portfolio & Risk checks hard limits.
4. If all checks pass, the paper order is recorded and positions update.
5. If a check fails, execution is blocked with a clear reason.

## Testing Strategy

### Signal Engine Tests

- Mutually exclusive market probability calculations.
- Related-market inconsistency detection.
- Liquidity and spread filters.
- Correct handling of stale snapshots.

### Portfolio & Risk Tests

- Maximum loss per order.
- Maximum investment per market.
- Match-level exposure limit.
- Team/path exposure limit.
- Before-and-after risk report calculation.

### Paper Portfolio Tests

- Simulated buy updates quantity, cost basis, and maximum loss.
- Current value and unrealized PnL update from latest price snapshot.
- Paper order records creation-time snapshot.

### UI Workflow Tests

- Opportunity list opens opportunity details.
- Selecting a match or team filters opportunities.
- Risk preview updates for the selected opportunity.
- Stale data blocks simulated execution.
- Failed risk checks display actionable reasons.

## Open Extension Points

The first version should leave clean extension points for:

- Real confirmed order generation.
- Wallet integration.
- Richer football probability modeling.
- Backtesting over stored snapshots.
- Cloud deployment and alerting.

These are not part of the first-version implementation scope.
