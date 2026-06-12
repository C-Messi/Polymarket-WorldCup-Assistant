# Polymarket World Cup Assistant Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local paper-mode Polymarket World Cup assistant with a FastAPI backend in `service/` and a React/Vite dashboard frontend in `web/`.

**Architecture:** The backend owns domain models, seeded local data, signal generation, risk checks, paper orders, and dashboard APIs. The frontend renders a three-column workstation: World Cup context, opportunity radar, and portfolio/risk. The first version uses deterministic local seed data and in-memory repositories so the app is useful and testable before live Polymarket integration.

**Tech Stack:** Python 3.12, FastAPI, Pydantic, pytest, httpx/TestClient, TypeScript, React, Vite, Vitest, React Testing Library, lucide-react.

---

## File Structure

Create the backend under `service/`:

- `service/pyproject.toml` defines backend dependencies and pytest configuration.
- `service/README.md` documents local backend commands.
- `service/app/__init__.py` marks the backend package.
- `service/app/main.py` creates the FastAPI app and wires routes.
- `service/app/domain/models.py` defines Pydantic domain models shared across modules.
- `service/app/domain/seed_data.py` provides deterministic World Cup and market seed data.
- `service/app/market_data.py` owns the in-memory market, snapshot, context, and news repository.
- `service/app/signals.py` calculates opportunity radar output.
- `service/app/risk.py` calculates risk reports and portfolio summaries.
- `service/app/orders.py` validates and executes paper orders.
- `service/app/api.py` exposes dashboard, refresh, opportunity, and paper-order endpoints.
- `service/tests/test_signals.py` covers signal generation.
- `service/tests/test_risk.py` covers hard risk limits.
- `service/tests/test_orders.py` covers stale data and simulated execution.
- `service/tests/test_api.py` covers API integration.

Create the frontend under `web/`:

- `web/package.json` defines frontend dependencies and scripts.
- `web/index.html` is the Vite entry HTML.
- `web/vite.config.ts` configures Vite and the dev proxy to `service`.
- `web/tsconfig.json` defines strict TypeScript settings.
- `web/src/main.tsx` mounts React.
- `web/src/App.tsx` owns top-level dashboard state and interactions.
- `web/src/api/client.ts` wraps backend API calls.
- `web/src/api/types.ts` mirrors backend response shapes.
- `web/src/components/WorldCupContextPanel.tsx` renders the left column.
- `web/src/components/OpportunityRadar.tsx` renders the center column.
- `web/src/components/OpportunityDetail.tsx` renders selected opportunity evidence and order controls.
- `web/src/components/PortfolioRiskPanel.tsx` renders the right column.
- `web/src/styles.css` defines the three-column workstation layout and responsive states.
- `web/src/test/setup.ts` configures React Testing Library.
- `web/src/App.test.tsx` covers the main dashboard workflow.
- `web/src/components/OpportunityRadar.test.tsx` covers opportunity filtering and selection.

Create repo-level helper files:

- `README.md` documents how to run backend and frontend together.
- `.gitignore` ignores Python, Node, and local data artifacts.

## Task 1: Backend Project Skeleton

**Files:**
- Create: `service/pyproject.toml`
- Create: `service/README.md`
- Create: `service/app/__init__.py`
- Create: `service/app/main.py`
- Create: `service/tests/test_api.py`

- [ ] **Step 1: Create backend package and dependency config**

Create `service/pyproject.toml`:

```toml
[project]
name = "worldcup-polymarket-service"
version = "0.1.0"
description = "Local backend for the Polymarket World Cup assistant"
requires-python = ">=3.12"
dependencies = [
  "fastapi>=0.115.0",
  "pydantic>=2.8.0",
  "uvicorn[standard]>=0.30.0",
]

[project.optional-dependencies]
dev = [
  "httpx>=0.27.0",
  "pytest>=8.3.0",
  "ruff>=0.6.0",
]

[tool.pytest.ini_options]
pythonpath = ["."]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"
```

Create `service/app/__init__.py`:

```python
"""Polymarket World Cup assistant backend."""
```

Create `service/README.md`:

```markdown
# World Cup Polymarket Service

Run tests:

```bash
uv run pytest
```

Run the API:

```bash
uv run uvicorn app.main:app --reload --port 8000
```
```

- [ ] **Step 2: Add a minimal FastAPI app**

Create `service/app/main.py`:

```python
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Polymarket World Cup Assistant")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 3: Add the first API test**

Create `service/tests/test_api.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 4: Run backend tests**

Run from `service/`:

```bash
uv run pytest
```

Expected: `1 passed`.

- [ ] **Step 5: Commit**

```bash
git add service/pyproject.toml service/README.md service/app/__init__.py service/app/main.py service/tests/test_api.py
git commit -m "feat: scaffold backend service"
```

## Task 2: Domain Models and Seed Data

**Files:**
- Create: `service/app/domain/models.py`
- Create: `service/app/domain/seed_data.py`
- Create: `service/tests/test_seed_data.py`

- [ ] **Step 1: Write seed data tests**

Create `service/tests/test_seed_data.py`:

```python
from app.domain.seed_data import build_seed_repository


def test_seed_repository_contains_linked_world_cup_markets() -> None:
    repo = build_seed_repository()

    markets = repo.list_markets()
    matches = repo.list_matches()

    assert len(markets) >= 3
    assert len(matches) >= 2
    assert all(market.related_match_ids or market.related_team_ids for market in markets)


def test_seed_snapshots_have_prices_and_timestamps() -> None:
    repo = build_seed_repository()

    for market in repo.list_markets():
        snapshot = repo.latest_snapshot(market.id)
        assert snapshot.market_id == market.id
        assert 0 < snapshot.bid <= snapshot.ask < 1
        assert snapshot.captured_at.endswith("Z")
```

- [ ] **Step 2: Define domain models**

Create `service/app/domain/models.py`:

```python
from typing import Literal

from pydantic import BaseModel, Field


MarketStatus = Literal["open", "closed", "resolved", "stale"]
OrderSide = Literal["buy", "sell"]
OrderStatus = Literal["draft", "executed", "blocked"]


class Outcome(BaseModel):
    id: str
    name: str


class Market(BaseModel):
    id: str
    title: str
    event: str
    outcomes: list[Outcome]
    close_time: str
    volume: float = Field(ge=0)
    liquidity: float = Field(ge=0)
    status: MarketStatus
    world_cup_tags: list[str]
    related_match_ids: list[str] = Field(default_factory=list)
    related_team_ids: list[str] = Field(default_factory=list)


class PriceSnapshot(BaseModel):
    market_id: str
    captured_at: str
    bid: float = Field(gt=0, lt=1)
    ask: float = Field(gt=0, lt=1)
    mid: float = Field(gt=0, lt=1)
    spread: float = Field(ge=0)
    order_book_summary: str
    source: str


class Team(BaseModel):
    id: str
    name: str
    group: str | None = None
    aliases: list[str] = Field(default_factory=list)


class Match(BaseModel):
    id: str
    stage_id: str
    home_team_id: str
    away_team_id: str
    start_time: str
    status: Literal["scheduled", "live", "final"]
    score: str | None = None


class TournamentStage(BaseModel):
    id: str
    name: str
    start_time: str
    end_time: str
    status: Literal["upcoming", "active", "complete"]


class NewsItem(BaseModel):
    id: str
    source: str
    published_at: str
    summary: str
    related_team_ids: list[str] = Field(default_factory=list)
    related_match_ids: list[str] = Field(default_factory=list)
    related_market_ids: list[str] = Field(default_factory=list)
    impact_tags: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)


class Opportunity(BaseModel):
    id: str
    market_id: str
    outcome_id: str
    side: OrderSide
    signal_types: list[str]
    current_price: float
    reference_range: tuple[float, float]
    edge_score: float
    liquidity_score: float
    risk_flags: list[str] = Field(default_factory=list)
    context_tags: list[str] = Field(default_factory=list)
    evidence: list[str]
    data_captured_at: str


class RiskRule(BaseModel):
    bankroll: float = Field(gt=0)
    max_loss_per_order: float = Field(gt=0)
    max_investment_per_market: float = Field(gt=0)
    max_exposure_per_match: float = Field(gt=0)
    max_exposure_per_team: float = Field(gt=0)


class RiskCheck(BaseModel):
    rule: str
    passed: bool
    current: float
    projected: float
    limit: float
    message: str


class RiskReport(BaseModel):
    allowed: bool
    checks: list[RiskCheck]
    stress_scenarios: list[str]


class PaperOrder(BaseModel):
    id: str
    opportunity_id: str
    market_id: str
    outcome_id: str
    side: OrderSide
    price: float = Field(gt=0, lt=1)
    size: float = Field(gt=0)
    max_loss: float = Field(ge=0)
    status: OrderStatus
    created_at: str
    price_snapshot_at: str
    risk_report: RiskReport


class PaperPosition(BaseModel):
    market_id: str
    outcome_id: str
    quantity: float
    cost_basis: float
    current_value: float
    max_loss: float
    realized_pnl: float = 0
    unrealized_pnl: float = 0
```

- [ ] **Step 3: Implement seed repository**

Create `service/app/domain/seed_data.py`:

```python
from app.market_data import InMemoryRepository
from app.domain.models import (
    Market,
    Match,
    NewsItem,
    Outcome,
    PriceSnapshot,
    Team,
    TournamentStage,
)


def build_seed_repository() -> InMemoryRepository:
    repo = InMemoryRepository()

    repo.replace_teams(
        [
            Team(id="arg", name="Argentina", group="A", aliases=["ARG"]),
            Team(id="fra", name="France", group="B", aliases=["FRA"]),
            Team(id="bra", name="Brazil", group="C", aliases=["BRA"]),
            Team(id="eng", name="England", group="D", aliases=["ENG"]),
        ]
    )
    repo.replace_stages(
        [
            TournamentStage(
                id="group",
                name="Group Stage",
                start_time="2026-06-11T00:00:00Z",
                end_time="2026-06-27T00:00:00Z",
                status="active",
            ),
            TournamentStage(
                id="knockout",
                name="Knockout Stage",
                start_time="2026-06-28T00:00:00Z",
                end_time="2026-07-19T00:00:00Z",
                status="upcoming",
            ),
        ]
    )
    repo.replace_matches(
        [
            Match(
                id="match-arg-fra",
                stage_id="group",
                home_team_id="arg",
                away_team_id="fra",
                start_time="2026-06-14T19:00:00Z",
                status="scheduled",
            ),
            Match(
                id="match-bra-eng",
                stage_id="group",
                home_team_id="bra",
                away_team_id="eng",
                start_time="2026-06-15T22:00:00Z",
                status="scheduled",
            ),
        ]
    )
    repo.replace_markets(
        [
            Market(
                id="m-arg-fra-winner",
                title="Argentina vs France winner",
                event="World Cup group match",
                outcomes=[Outcome(id="arg", name="Argentina"), Outcome(id="fra", name="France")],
                close_time="2026-06-14T19:00:00Z",
                volume=125000,
                liquidity=42000,
                status="open",
                world_cup_tags=["match", "group"],
                related_match_ids=["match-arg-fra"],
                related_team_ids=["arg", "fra"],
            ),
            Market(
                id="m-bra-eng-winner",
                title="Brazil vs England winner",
                event="World Cup group match",
                outcomes=[Outcome(id="bra", name="Brazil"), Outcome(id="eng", name="England")],
                close_time="2026-06-15T22:00:00Z",
                volume=98000,
                liquidity=35000,
                status="open",
                world_cup_tags=["match", "group"],
                related_match_ids=["match-bra-eng"],
                related_team_ids=["bra", "eng"],
            ),
            Market(
                id="m-arg-advance",
                title="Argentina to advance from group",
                event="World Cup group qualification",
                outcomes=[Outcome(id="yes", name="Yes"), Outcome(id="no", name="No")],
                close_time="2026-06-27T00:00:00Z",
                volume=76000,
                liquidity=28000,
                status="open",
                world_cup_tags=["team", "group"],
                related_team_ids=["arg"],
            ),
        ]
    )
    repo.replace_snapshots(
        [
            PriceSnapshot(
                market_id="m-arg-fra-winner",
                captured_at="2026-06-12T08:00:00Z",
                bid=0.47,
                ask=0.51,
                mid=0.49,
                spread=0.04,
                order_book_summary="$8.5k within 4c",
                source="seed",
            ),
            PriceSnapshot(
                market_id="m-bra-eng-winner",
                captured_at="2026-06-12T08:00:00Z",
                bid=0.55,
                ask=0.59,
                mid=0.57,
                spread=0.04,
                order_book_summary="$7.1k within 4c",
                source="seed",
            ),
            PriceSnapshot(
                market_id="m-arg-advance",
                captured_at="2026-06-12T08:00:00Z",
                bid=0.66,
                ask=0.70,
                mid=0.68,
                spread=0.04,
                order_book_summary="$5.4k within 4c",
                source="seed",
            ),
        ]
    )
    repo.replace_news(
        [
            NewsItem(
                id="news-arg-training",
                source="seed",
                published_at="2026-06-12T07:30:00Z",
                summary="Argentina completed training with no new availability concerns.",
                related_team_ids=["arg"],
                related_match_ids=["match-arg-fra"],
                related_market_ids=["m-arg-fra-winner", "m-arg-advance"],
                impact_tags=["availability"],
                confidence=0.7,
            )
        ]
    )
    return repo
```

- [ ] **Step 4: Add repository class required by seed data**

Create `service/app/market_data.py`:

```python
from app.domain.models import Market, Match, NewsItem, PriceSnapshot, Team, TournamentStage


class InMemoryRepository:
    def __init__(self) -> None:
        self._markets: dict[str, Market] = {}
        self._snapshots: dict[str, PriceSnapshot] = {}
        self._teams: dict[str, Team] = {}
        self._matches: dict[str, Match] = {}
        self._stages: dict[str, TournamentStage] = {}
        self._news: dict[str, NewsItem] = {}

    def replace_markets(self, markets: list[Market]) -> None:
        self._markets = {market.id: market for market in markets}

    def replace_snapshots(self, snapshots: list[PriceSnapshot]) -> None:
        self._snapshots = {snapshot.market_id: snapshot for snapshot in snapshots}

    def replace_teams(self, teams: list[Team]) -> None:
        self._teams = {team.id: team for team in teams}

    def replace_matches(self, matches: list[Match]) -> None:
        self._matches = {match.id: match for match in matches}

    def replace_stages(self, stages: list[TournamentStage]) -> None:
        self._stages = {stage.id: stage for stage in stages}

    def replace_news(self, news_items: list[NewsItem]) -> None:
        self._news = {item.id: item for item in news_items}

    def list_markets(self) -> list[Market]:
        return list(self._markets.values())

    def get_market(self, market_id: str) -> Market:
        return self._markets[market_id]

    def latest_snapshot(self, market_id: str) -> PriceSnapshot:
        return self._snapshots[market_id]

    def list_snapshots(self) -> list[PriceSnapshot]:
        return list(self._snapshots.values())

    def list_teams(self) -> list[Team]:
        return list(self._teams.values())

    def list_matches(self) -> list[Match]:
        return list(self._matches.values())

    def list_stages(self) -> list[TournamentStage]:
        return list(self._stages.values())

    def list_news(self) -> list[NewsItem]:
        return list(self._news.values())
```

- [ ] **Step 5: Run seed tests**

Run from `service/`:

```bash
uv run pytest tests/test_seed_data.py
```

Expected: `2 passed`.

- [ ] **Step 6: Run all backend tests**

Run from `service/`:

```bash
uv run pytest
```

Expected: all tests pass.

- [ ] **Step 7: Commit**

```bash
git add service/app/domain/models.py service/app/domain/seed_data.py service/app/market_data.py service/tests/test_seed_data.py
git commit -m "feat: add backend domain seed data"
```

## Task 3: Signal Engine

**Files:**
- Create: `service/app/signals.py`
- Create: `service/tests/test_signals.py`

- [ ] **Step 1: Write signal engine tests**

Create `service/tests/test_signals.py`:

```python
from app.domain.seed_data import build_seed_repository
from app.signals import build_opportunities


def test_build_opportunities_returns_ranked_candidates() -> None:
    repo = build_seed_repository()

    opportunities = build_opportunities(repo)

    assert len(opportunities) >= 2
    assert opportunities == sorted(opportunities, key=lambda item: item.edge_score, reverse=True)
    assert all(opportunity.evidence for opportunity in opportunities)


def test_opportunities_include_liquidity_and_context_signals() -> None:
    repo = build_seed_repository()

    opportunities = build_opportunities(repo)

    signal_types = {signal for opportunity in opportunities for signal in opportunity.signal_types}
    context_tags = {tag for opportunity in opportunities for tag in opportunity.context_tags}
    assert "liquidity" in signal_types
    assert "world-cup-context" in signal_types
    assert "match" in context_tags or "team" in context_tags
```

- [ ] **Step 2: Implement signal generation**

Create `service/app/signals.py`:

```python
from app.domain.models import Opportunity
from app.market_data import InMemoryRepository


def build_opportunities(repo: InMemoryRepository) -> list[Opportunity]:
    opportunities: list[Opportunity] = []

    for market in repo.list_markets():
        if market.status != "open":
            continue

        snapshot = repo.latest_snapshot(market.id)
        liquidity_score = min(1.0, market.liquidity / 50_000)
        spread_penalty = min(0.3, snapshot.spread * 3)
        context_bonus = 0.08 if market.related_match_ids or market.related_team_ids else 0
        structure_score = 0.12 if len(market.outcomes) == 2 else 0.06
        edge_score = round(structure_score + liquidity_score * 0.25 + context_bonus - spread_penalty, 4)

        context_tags: list[str] = []
        if market.related_match_ids:
            context_tags.append("match")
        if market.related_team_ids:
            context_tags.append("team")

        risk_flags: list[str] = []
        if snapshot.spread > 0.06:
            risk_flags.append("wide-spread")
        if market.liquidity < 10_000:
            risk_flags.append("thin-liquidity")

        opportunities.append(
            Opportunity(
                id=f"opp-{market.id}",
                market_id=market.id,
                outcome_id=market.outcomes[0].id,
                side="buy",
                signal_types=["market-structure", "liquidity", "world-cup-context"],
                current_price=snapshot.ask,
                reference_range=(max(0.01, snapshot.mid - 0.03), min(0.99, snapshot.mid + 0.05)),
                edge_score=edge_score,
                liquidity_score=round(liquidity_score, 4),
                risk_flags=risk_flags,
                context_tags=context_tags,
                evidence=[
                    f"Bid/ask spread is {snapshot.spread:.2f}.",
                    f"Liquidity is ${market.liquidity:,.0f}.",
                    "Market is linked to World Cup context.",
                ],
                data_captured_at=snapshot.captured_at,
            )
        )

    return sorted(opportunities, key=lambda item: item.edge_score, reverse=True)
```

- [ ] **Step 3: Run signal tests**

Run from `service/`:

```bash
uv run pytest tests/test_signals.py
```

Expected: `2 passed`.

- [ ] **Step 4: Run all backend tests**

Run from `service/`:

```bash
uv run pytest
```

Expected: all tests pass.

- [ ] **Step 5: Commit**

```bash
git add service/app/signals.py service/tests/test_signals.py
git commit -m "feat: add opportunity signal engine"
```

## Task 4: Portfolio Risk and Paper Orders

**Files:**
- Create: `service/app/risk.py`
- Create: `service/app/orders.py`
- Create: `service/tests/test_risk.py`
- Create: `service/tests/test_orders.py`

- [ ] **Step 1: Write risk tests**

Create `service/tests/test_risk.py`:

```python
from app.domain.models import PaperPosition, RiskRule
from app.domain.seed_data import build_seed_repository
from app.risk import PaperPortfolio, calculate_risk_report


def test_risk_report_blocks_order_above_max_loss() -> None:
    repo = build_seed_repository()
    rules = RiskRule(
        bankroll=1_000,
        max_loss_per_order=50,
        max_investment_per_market=200,
        max_exposure_per_match=300,
        max_exposure_per_team=300,
    )
    portfolio = PaperPortfolio(rules=rules)

    market = repo.get_market("m-arg-fra-winner")
    report = calculate_risk_report(
        portfolio=portfolio,
        market=market,
        price=0.5,
        size=150,
    )

    assert report.allowed is False
    assert any(check.rule == "max_loss_per_order" and not check.passed for check in report.checks)


def test_risk_report_allows_small_order() -> None:
    repo = build_seed_repository()
    rules = RiskRule(
        bankroll=1_000,
        max_loss_per_order=100,
        max_investment_per_market=200,
        max_exposure_per_match=300,
        max_exposure_per_team=300,
    )
    portfolio = PaperPortfolio(rules=rules)

    market = repo.get_market("m-arg-fra-winner")
    report = calculate_risk_report(
        portfolio=portfolio,
        market=market,
        price=0.5,
        size=100,
    )

    assert report.allowed is True
    assert all(check.passed for check in report.checks)


def test_portfolio_summary_includes_existing_position_value() -> None:
    rules = RiskRule(
        bankroll=1_000,
        max_loss_per_order=100,
        max_investment_per_market=200,
        max_exposure_per_match=300,
        max_exposure_per_team=300,
    )
    portfolio = PaperPortfolio(rules=rules)
    portfolio.positions.append(
        PaperPosition(
            market_id="m-arg-fra-winner",
            outcome_id="arg",
            quantity=10,
            cost_basis=5,
            current_value=6,
            max_loss=5,
        )
    )

    summary = portfolio.summary()

    assert summary["bankroll"] == 1_000
    assert summary["position_count"] == 1
    assert summary["current_value"] == 6
```

- [ ] **Step 2: Implement risk module**

Create `service/app/risk.py`:

```python
from pydantic import BaseModel, Field

from app.domain.models import Market, PaperPosition, RiskCheck, RiskReport, RiskRule


class PaperPortfolio(BaseModel):
    rules: RiskRule = Field(
        default_factory=lambda: RiskRule(
            bankroll=1_000,
            max_loss_per_order=100,
            max_investment_per_market=250,
            max_exposure_per_match=350,
            max_exposure_per_team=350,
        )
    )
    positions: list[PaperPosition] = Field(default_factory=list)

    def market_exposure(self, market_id: str) -> float:
        return sum(position.max_loss for position in self.positions if position.market_id == market_id)

    def summary(self) -> dict[str, float | int]:
        return {
            "bankroll": self.rules.bankroll,
            "used_capital": sum(position.cost_basis for position in self.positions),
            "current_value": sum(position.current_value for position in self.positions),
            "max_loss": sum(position.max_loss for position in self.positions),
            "position_count": len(self.positions),
        }


def _check(rule: str, current: float, projected: float, limit: float) -> RiskCheck:
    passed = projected <= limit
    return RiskCheck(
        rule=rule,
        passed=passed,
        current=current,
        projected=projected,
        limit=limit,
        message=(
            f"{rule} passes: projected {projected:.2f} <= {limit:.2f}"
            if passed
            else f"{rule} fails: projected {projected:.2f} > {limit:.2f}"
        ),
    )


def calculate_risk_report(
    portfolio: PaperPortfolio,
    market: Market,
    price: float,
    size: float,
) -> RiskReport:
    order_loss = price * size
    market_current = portfolio.market_exposure(market.id)

    checks = [
        _check("max_loss_per_order", 0, order_loss, portfolio.rules.max_loss_per_order),
        _check(
            "max_investment_per_market",
            market_current,
            market_current + order_loss,
            portfolio.rules.max_investment_per_market,
        ),
    ]

    match_current = 0.0
    team_current = 0.0
    checks.append(
        _check(
            "max_exposure_per_match",
            match_current,
            match_current + order_loss,
            portfolio.rules.max_exposure_per_match,
        )
    )
    checks.append(
        _check(
            "max_exposure_per_team",
            team_current,
            team_current + order_loss,
            portfolio.rules.max_exposure_per_team,
        )
    )

    return RiskReport(
        allowed=all(check.passed for check in checks),
        checks=checks,
        stress_scenarios=[
            "Popular team wins tournament: review correlated team exposure.",
            "Selected match resolves against position: max loss equals order cost.",
        ],
    )
```

- [ ] **Step 3: Write order tests**

Create `service/tests/test_orders.py`:

```python
import pytest

from app.domain.seed_data import build_seed_repository
from app.orders import OrderDraftError, execute_paper_order
from app.risk import PaperPortfolio
from app.signals import build_opportunities


def test_execute_paper_order_records_position() -> None:
    repo = build_seed_repository()
    portfolio = PaperPortfolio()
    opportunity = build_opportunities(repo)[0]

    order = execute_paper_order(
        repo=repo,
        portfolio=portfolio,
        opportunity_id=opportunity.id,
        size=10,
        max_snapshot_age_minutes=10_000,
    )

    assert order.status == "executed"
    assert len(portfolio.positions) == 1
    assert portfolio.positions[0].market_id == order.market_id


def test_execute_paper_order_blocks_stale_snapshot() -> None:
    repo = build_seed_repository()
    portfolio = PaperPortfolio()
    opportunity = build_opportunities(repo)[0]

    with pytest.raises(OrderDraftError, match="stale"):
        execute_paper_order(
            repo=repo,
            portfolio=portfolio,
            opportunity_id=opportunity.id,
            size=10,
            max_snapshot_age_minutes=1,
        )
```

- [ ] **Step 4: Implement paper order execution**

Create `service/app/orders.py`:

```python
from datetime import UTC, datetime
from uuid import uuid4

from app.domain.models import PaperOrder, PaperPosition
from app.market_data import InMemoryRepository
from app.risk import PaperPortfolio, calculate_risk_report
from app.signals import build_opportunities


class OrderDraftError(ValueError):
    pass


def _parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def _snapshot_age_minutes(snapshot_time: str) -> float:
    captured_at = _parse_utc(snapshot_time)
    return (datetime.now(UTC) - captured_at).total_seconds() / 60


def execute_paper_order(
    repo: InMemoryRepository,
    portfolio: PaperPortfolio,
    opportunity_id: str,
    size: float,
    max_snapshot_age_minutes: int = 15,
) -> PaperOrder:
    opportunities = {opportunity.id: opportunity for opportunity in build_opportunities(repo)}
    if opportunity_id not in opportunities:
        raise OrderDraftError(f"Unknown opportunity: {opportunity_id}")

    opportunity = opportunities[opportunity_id]
    market = repo.get_market(opportunity.market_id)
    if market.status != "open":
        raise OrderDraftError(f"Market {market.id} is not open")

    snapshot = repo.latest_snapshot(market.id)
    if _snapshot_age_minutes(snapshot.captured_at) > max_snapshot_age_minutes:
        raise OrderDraftError("Price snapshot is stale; refresh before paper execution")

    risk_report = calculate_risk_report(
        portfolio=portfolio,
        market=market,
        price=opportunity.current_price,
        size=size,
    )
    if not risk_report.allowed:
        raise OrderDraftError("Risk checks failed")

    max_loss = opportunity.current_price * size
    order = PaperOrder(
        id=f"paper-{uuid4()}",
        opportunity_id=opportunity.id,
        market_id=market.id,
        outcome_id=opportunity.outcome_id,
        side=opportunity.side,
        price=opportunity.current_price,
        size=size,
        max_loss=max_loss,
        status="executed",
        created_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        price_snapshot_at=snapshot.captured_at,
        risk_report=risk_report,
    )
    portfolio.positions.append(
        PaperPosition(
            market_id=order.market_id,
            outcome_id=order.outcome_id,
            quantity=size,
            cost_basis=max_loss,
            current_value=max_loss,
            max_loss=max_loss,
        )
    )
    return order
```

- [ ] **Step 5: Run risk and order tests**

Run from `service/`:

```bash
uv run pytest tests/test_risk.py tests/test_orders.py
```

Expected: all tests pass.

- [ ] **Step 6: Run all backend tests**

Run from `service/`:

```bash
uv run pytest
```

Expected: all tests pass.

- [ ] **Step 7: Commit**

```bash
git add service/app/risk.py service/app/orders.py service/tests/test_risk.py service/tests/test_orders.py
git commit -m "feat: add paper portfolio risk checks"
```

## Task 5: Backend Dashboard API

**Files:**
- Create: `service/app/api.py`
- Modify: `service/app/main.py`
- Modify: `service/tests/test_api.py`

- [ ] **Step 1: Replace API tests with dashboard integration tests**

Modify `service/tests/test_api.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_dashboard_returns_three_column_payload() -> None:
    client = TestClient(app)

    response = client.get("/api/dashboard")

    assert response.status_code == 200
    payload = response.json()
    assert payload["context"]["matches"]
    assert payload["opportunities"]
    assert payload["portfolio"]["bankroll"] == 1000


def test_paper_order_endpoint_executes_simulated_order() -> None:
    client = TestClient(app)
    opportunity_id = client.get("/api/dashboard").json()["opportunities"][0]["id"]

    response = client.post(
        "/api/paper-orders",
        json={"opportunity_id": opportunity_id, "size": 5, "max_snapshot_age_minutes": 10000},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "executed"
```

- [ ] **Step 2: Implement API router**

Create `service/app/api.py`:

```python
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.domain.seed_data import build_seed_repository
from app.orders import OrderDraftError, execute_paper_order
from app.risk import PaperPortfolio
from app.signals import build_opportunities


router = APIRouter(prefix="/api")
repo = build_seed_repository()
portfolio = PaperPortfolio()


class PaperOrderRequest(BaseModel):
    opportunity_id: str
    size: float = Field(gt=0)
    max_snapshot_age_minutes: int = Field(default=15, gt=0)


@router.get("/dashboard")
def dashboard() -> dict[str, object]:
    return {
        "context": {
            "teams": [team.model_dump() for team in repo.list_teams()],
            "matches": [match.model_dump() for match in repo.list_matches()],
            "stages": [stage.model_dump() for stage in repo.list_stages()],
            "news": [item.model_dump() for item in repo.list_news()],
        },
        "markets": [market.model_dump() for market in repo.list_markets()],
        "snapshots": [snapshot.model_dump() for snapshot in repo.list_snapshots()],
        "opportunities": [opportunity.model_dump() for opportunity in build_opportunities(repo)],
        "portfolio": portfolio.summary(),
    }


@router.post("/refresh")
def refresh() -> dict[str, str]:
    return {"status": "refreshed", "mode": "seed"}


@router.post("/paper-orders")
def paper_orders(request: PaperOrderRequest) -> dict[str, object]:
    try:
        order = execute_paper_order(
            repo=repo,
            portfolio=portfolio,
            opportunity_id=request.opportunity_id,
            size=request.size,
            max_snapshot_age_minutes=request.max_snapshot_age_minutes,
        )
    except OrderDraftError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return order.model_dump()
```

- [ ] **Step 3: Wire router into FastAPI app**

Modify `service/app/main.py`:

```python
from fastapi import FastAPI

from app.api import router as api_router


def create_app() -> FastAPI:
    app = FastAPI(title="Polymarket World Cup Assistant")
    app.include_router(api_router)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 4: Run API tests**

Run from `service/`:

```bash
uv run pytest tests/test_api.py
```

Expected: all tests pass.

- [ ] **Step 5: Run all backend tests**

Run from `service/`:

```bash
uv run pytest
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

```bash
git add service/app/api.py service/app/main.py service/tests/test_api.py
git commit -m "feat: expose dashboard api"
```

## Task 6: Frontend Project Skeleton

**Files:**
- Create: `web/package.json`
- Create: `web/index.html`
- Create: `web/vite.config.ts`
- Create: `web/tsconfig.json`
- Create: `web/src/main.tsx`
- Create: `web/src/App.tsx`
- Create: `web/src/styles.css`
- Create: `web/src/test/setup.ts`
- Create: `web/src/App.test.tsx`

- [ ] **Step 1: Create frontend config**

Create `web/package.json`:

```json
{
  "name": "worldcup-polymarket-web",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite --host 127.0.0.1",
    "build": "tsc && vite build",
    "test": "vitest run",
    "lint": "tsc --noEmit"
  },
  "dependencies": {
    "@vitejs/plugin-react": "^4.3.0",
    "lucide-react": "^0.468.0",
    "vite": "^5.4.0",
    "typescript": "^5.5.0",
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@testing-library/jest-dom": "^6.4.0",
    "@testing-library/react": "^16.0.0",
    "@testing-library/user-event": "^14.5.0",
    "@types/react": "^18.3.0",
    "@types/react-dom": "^18.3.0",
    "jsdom": "^24.1.0",
    "vitest": "^2.0.0"
  }
}
```

Create `web/index.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>World Cup Polymarket Assistant</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

Create `web/vite.config.ts`:

```ts
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/health": "http://127.0.0.1:8000"
    }
  },
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts"
  }
});
```

Create `web/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["DOM", "DOM.Iterable", "ES2020"],
    "allowJs": false,
    "skipLibCheck": true,
    "esModuleInterop": true,
    "allowSyntheticDefaultImports": true,
    "strict": true,
    "forceConsistentCasingInFileNames": true,
    "module": "ESNext",
    "moduleResolution": "Node",
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "types": ["vitest/globals", "@testing-library/jest-dom"]
  },
  "include": ["src"],
  "references": []
}
```

- [ ] **Step 2: Add minimal React app**

Create `web/src/main.tsx`:

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { App } from "./App";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
```

Create `web/src/App.tsx`:

```tsx
export function App() {
  return (
    <main className="app-shell">
      <section className="panel">
        <h1>World Cup Context</h1>
      </section>
      <section className="panel">
        <h1>Opportunity Radar</h1>
      </section>
      <section className="panel">
        <h1>Portfolio Risk</h1>
      </section>
    </main>
  );
}
```

Create `web/src/styles.css`:

```css
:root {
  color: #172026;
  background: #eef3f7;
  font-family:
    Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

body {
  margin: 0;
}

.app-shell {
  display: grid;
  grid-template-columns: minmax(260px, 0.85fr) minmax(360px, 1.3fr) minmax(280px, 0.95fr);
  gap: 12px;
  min-height: 100vh;
  padding: 12px;
  box-sizing: border-box;
}

.panel {
  min-width: 0;
  border: 1px solid #d6dee5;
  border-radius: 8px;
  background: #fbfcfd;
  padding: 16px;
}

.panel h1 {
  margin: 0;
  font-size: 18px;
  line-height: 1.25;
}

@media (max-width: 980px) {
  .app-shell {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **Step 3: Add smoke test**

Create `web/src/test/setup.ts`:

```ts
import "@testing-library/jest-dom/vitest";
```

Create `web/src/App.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { App } from "./App";

test("renders the three dashboard columns", () => {
  render(<App />);

  expect(screen.getByText("World Cup Context")).toBeInTheDocument();
  expect(screen.getByText("Opportunity Radar")).toBeInTheDocument();
  expect(screen.getByText("Portfolio Risk")).toBeInTheDocument();
});
```

- [ ] **Step 4: Install dependencies**

Run from `web/`:

```bash
npm install
```

Expected: dependencies install and `package-lock.json` is created.

- [ ] **Step 5: Run frontend tests**

Run from `web/`:

```bash
npm test
```

Expected: `1 passed`.

- [ ] **Step 6: Run frontend build**

Run from `web/`:

```bash
npm run build
```

Expected: TypeScript and Vite build succeed.

- [ ] **Step 7: Commit**

```bash
git add web/package.json web/package-lock.json web/index.html web/vite.config.ts web/tsconfig.json web/src/main.tsx web/src/App.tsx web/src/styles.css web/src/test/setup.ts web/src/App.test.tsx
git commit -m "feat: scaffold frontend dashboard"
```

## Task 7: Frontend API Client and Dashboard Types

**Files:**
- Create: `web/src/api/types.ts`
- Create: `web/src/api/client.ts`
- Modify: `web/src/App.tsx`
- Modify: `web/src/App.test.tsx`

- [ ] **Step 1: Create frontend API types**

Create `web/src/api/types.ts`:

```ts
export type Team = {
  id: string;
  name: string;
  group: string | null;
  aliases: string[];
};

export type Match = {
  id: string;
  stage_id: string;
  home_team_id: string;
  away_team_id: string;
  start_time: string;
  status: "scheduled" | "live" | "final";
  score: string | null;
};

export type NewsItem = {
  id: string;
  source: string;
  published_at: string;
  summary: string;
  related_team_ids: string[];
  related_match_ids: string[];
  related_market_ids: string[];
  impact_tags: string[];
  confidence: number;
};

export type Market = {
  id: string;
  title: string;
  event: string;
  close_time: string;
  volume: number;
  liquidity: number;
  status: string;
  world_cup_tags: string[];
  related_match_ids: string[];
  related_team_ids: string[];
};

export type Opportunity = {
  id: string;
  market_id: string;
  outcome_id: string;
  side: "buy" | "sell";
  signal_types: string[];
  current_price: number;
  reference_range: [number, number];
  edge_score: number;
  liquidity_score: number;
  risk_flags: string[];
  context_tags: string[];
  evidence: string[];
  data_captured_at: string;
};

export type PortfolioSummary = {
  bankroll: number;
  used_capital: number;
  current_value: number;
  max_loss: number;
  position_count: number;
};

export type DashboardPayload = {
  context: {
    teams: Team[];
    matches: Match[];
    stages: unknown[];
    news: NewsItem[];
  };
  markets: Market[];
  snapshots: unknown[];
  opportunities: Opportunity[];
  portfolio: PortfolioSummary;
};
```

- [ ] **Step 2: Create API client**

Create `web/src/api/client.ts`:

```ts
import type { DashboardPayload } from "./types";

export async function fetchDashboard(): Promise<DashboardPayload> {
  const response = await fetch("/api/dashboard");
  if (!response.ok) {
    throw new Error(`Dashboard request failed: ${response.status}`);
  }
  return response.json() as Promise<DashboardPayload>;
}

export async function executePaperOrder(opportunityId: string, size: number) {
  const response = await fetch("/api/paper-orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      opportunity_id: opportunityId,
      size,
      max_snapshot_age_minutes: 10000
    })
  });
  if (!response.ok) {
    const payload = await response.json();
    throw new Error(payload.detail ?? `Paper order failed: ${response.status}`);
  }
  return response.json();
}
```

- [ ] **Step 3: Update App to load dashboard data**

Modify `web/src/App.tsx`:

```tsx
import { useEffect, useState } from "react";
import { fetchDashboard } from "./api/client";
import type { DashboardPayload, Opportunity } from "./api/types";

export function App() {
  const [dashboard, setDashboard] = useState<DashboardPayload | null>(null);
  const [selectedOpportunityId, setSelectedOpportunityId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDashboard()
      .then((payload) => {
        setDashboard(payload);
        setSelectedOpportunityId(payload.opportunities[0]?.id ?? null);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  if (error) {
    return <main className="app-shell single"><p role="alert">{error}</p></main>;
  }

  if (!dashboard) {
    return <main className="app-shell single">Loading dashboard...</main>;
  }

  const selectedOpportunity: Opportunity | undefined = dashboard.opportunities.find(
    (opportunity) => opportunity.id === selectedOpportunityId
  );

  return (
    <main className="app-shell">
      <section className="panel">
        <h1>World Cup Context</h1>
        <p>{dashboard.context.matches.length} matches tracked</p>
      </section>
      <section className="panel">
        <h1>Opportunity Radar</h1>
        <button type="button" onClick={() => setSelectedOpportunityId(dashboard.opportunities[0]?.id ?? null)}>
          Select top opportunity
        </button>
        <p>{selectedOpportunity?.id ?? "No opportunity selected"}</p>
      </section>
      <section className="panel">
        <h1>Portfolio Risk</h1>
        <p>Bankroll ${dashboard.portfolio.bankroll}</p>
      </section>
    </main>
  );
}
```

- [ ] **Step 4: Update App test with mocked fetch**

Modify `web/src/App.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import { App } from "./App";

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => ({
      ok: true,
      json: async () => ({
        context: {
          teams: [],
          matches: [{ id: "match-1", stage_id: "group", home_team_id: "a", away_team_id: "b", start_time: "", status: "scheduled", score: null }],
          stages: [],
          news: []
        },
        markets: [],
        snapshots: [],
        opportunities: [
          {
            id: "opp-1",
            market_id: "m-1",
            outcome_id: "yes",
            side: "buy",
            signal_types: ["liquidity"],
            current_price: 0.55,
            reference_range: [0.5, 0.6],
            edge_score: 0.2,
            liquidity_score: 0.7,
            risk_flags: [],
            context_tags: ["match"],
            evidence: ["Liquid market"],
            data_captured_at: "2026-06-12T08:00:00Z"
          }
        ],
        portfolio: {
          bankroll: 1000,
          used_capital: 0,
          current_value: 0,
          max_loss: 0,
          position_count: 0
        }
      })
    }))
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

test("renders loaded dashboard data", async () => {
  render(<App />);

  expect(await screen.findByText("World Cup Context")).toBeInTheDocument();
  expect(screen.getByText("1 matches tracked")).toBeInTheDocument();
  expect(screen.getByText("Bankroll $1000")).toBeInTheDocument();
});
```

- [ ] **Step 5: Run frontend tests**

Run from `web/`:

```bash
npm test
```

Expected: all tests pass.

- [ ] **Step 6: Run frontend build**

Run from `web/`:

```bash
npm run build
```

Expected: build succeeds.

- [ ] **Step 7: Commit**

```bash
git add web/src/api/types.ts web/src/api/client.ts web/src/App.tsx web/src/App.test.tsx
git commit -m "feat: load dashboard data in frontend"
```

## Task 8: Three-Column Dashboard Components

**Files:**
- Create: `web/src/components/WorldCupContextPanel.tsx`
- Create: `web/src/components/OpportunityRadar.tsx`
- Create: `web/src/components/OpportunityDetail.tsx`
- Create: `web/src/components/PortfolioRiskPanel.tsx`
- Create: `web/src/components/OpportunityRadar.test.tsx`
- Modify: `web/src/App.tsx`
- Modify: `web/src/styles.css`

- [ ] **Step 1: Create component test**

Create `web/src/components/OpportunityRadar.test.tsx`:

```tsx
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { OpportunityRadar } from "./OpportunityRadar";
import type { Opportunity } from "../api/types";

const opportunities: Opportunity[] = [
  {
    id: "opp-a",
    market_id: "m-a",
    outcome_id: "yes",
    side: "buy",
    signal_types: ["market-structure"],
    current_price: 0.42,
    reference_range: [0.4, 0.5],
    edge_score: 0.3,
    liquidity_score: 0.8,
    risk_flags: [],
    context_tags: ["match"],
    evidence: ["Good structure"],
    data_captured_at: "2026-06-12T08:00:00Z"
  }
];

test("selects an opportunity", async () => {
  const onSelect = vi.fn();
  render(
    <OpportunityRadar
      opportunities={opportunities}
      selectedOpportunityId={null}
      onSelect={onSelect}
    />
  );

  await userEvent.click(screen.getByRole("button", { name: /opp-a/i }));

  expect(onSelect).toHaveBeenCalledWith("opp-a");
});
```

- [ ] **Step 2: Implement left context panel**

Create `web/src/components/WorldCupContextPanel.tsx`:

```tsx
import type { DashboardPayload } from "../api/types";

type Props = {
  context: DashboardPayload["context"];
};

export function WorldCupContextPanel({ context }: Props) {
  return (
    <section className="panel context-panel">
      <div className="panel-header">
        <h1>World Cup</h1>
        <span>{context.matches.length} matches</span>
      </div>
      <div className="stack">
        {context.matches.map((match) => (
          <article className="row-card" key={match.id}>
            <strong>{match.home_team_id.toUpperCase()} vs {match.away_team_id.toUpperCase()}</strong>
            <span>{match.status} · {match.start_time}</span>
          </article>
        ))}
      </div>
      <div className="news-list">
        {context.news.map((item) => (
          <p key={item.id}>{item.summary}</p>
        ))}
      </div>
    </section>
  );
}
```

- [ ] **Step 3: Implement opportunity radar**

Create `web/src/components/OpportunityRadar.tsx`:

```tsx
import { Radar } from "lucide-react";
import type { Opportunity } from "../api/types";

type Props = {
  opportunities: Opportunity[];
  selectedOpportunityId: string | null;
  onSelect: (opportunityId: string) => void;
};

export function OpportunityRadar({ opportunities, selectedOpportunityId, onSelect }: Props) {
  return (
    <section className="panel radar-panel">
      <div className="panel-header">
        <h1>Opportunity Radar</h1>
        <Radar aria-hidden="true" size={20} />
      </div>
      <div className="stack">
        {opportunities.map((opportunity) => (
          <button
            className={opportunity.id === selectedOpportunityId ? "opportunity selected" : "opportunity"}
            key={opportunity.id}
            type="button"
            onClick={() => onSelect(opportunity.id)}
          >
            <span>{opportunity.id}</span>
            <strong>{Math.round(opportunity.edge_score * 100)} edge</strong>
            <small>
              {opportunity.side.toUpperCase()} @ {opportunity.current_price.toFixed(2)}
            </small>
          </button>
        ))}
      </div>
    </section>
  );
}
```

- [ ] **Step 4: Implement opportunity detail**

Create `web/src/components/OpportunityDetail.tsx`:

```tsx
import { Play } from "lucide-react";
import type { Opportunity } from "../api/types";

type Props = {
  opportunity: Opportunity | undefined;
  onSimulate: () => void;
  actionState: string | null;
};

export function OpportunityDetail({ opportunity, onSimulate, actionState }: Props) {
  if (!opportunity) {
    return <div className="detail-empty">Select an opportunity</div>;
  }

  return (
    <aside className="opportunity-detail">
      <h2>{opportunity.id}</h2>
      <p>
        Price {opportunity.current_price.toFixed(2)} · Range{" "}
        {opportunity.reference_range[0].toFixed(2)}-
        {opportunity.reference_range[1].toFixed(2)}
      </p>
      <ul>
        {opportunity.evidence.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      <button className="primary-action" type="button" onClick={onSimulate}>
        <Play aria-hidden="true" size={16} />
        Simulate order
      </button>
      {actionState ? <p role="status">{actionState}</p> : null}
    </aside>
  );
}
```

- [ ] **Step 5: Implement portfolio panel**

Create `web/src/components/PortfolioRiskPanel.tsx`:

```tsx
import type { Opportunity, PortfolioSummary } from "../api/types";

type Props = {
  portfolio: PortfolioSummary;
  selectedOpportunity: Opportunity | undefined;
};

export function PortfolioRiskPanel({ portfolio, selectedOpportunity }: Props) {
  const projectedLoss = selectedOpportunity ? selectedOpportunity.current_price * 10 : 0;

  return (
    <section className="panel risk-panel">
      <div className="panel-header">
        <h1>Portfolio Risk</h1>
        <span>Paper</span>
      </div>
      <dl className="metrics">
        <div>
          <dt>Bankroll</dt>
          <dd>${portfolio.bankroll.toFixed(0)}</dd>
        </div>
        <div>
          <dt>Used</dt>
          <dd>${portfolio.used_capital.toFixed(2)}</dd>
        </div>
        <div>
          <dt>Max loss</dt>
          <dd>${portfolio.max_loss.toFixed(2)}</dd>
        </div>
      </dl>
      <div className="risk-preview">
        <strong>Selected order preview</strong>
        <span>${projectedLoss.toFixed(2)} paper max loss at size 10</span>
      </div>
    </section>
  );
}
```

- [ ] **Step 6: Wire components into App**

Modify `web/src/App.tsx`:

```tsx
import { useEffect, useMemo, useState } from "react";
import { executePaperOrder, fetchDashboard } from "./api/client";
import type { DashboardPayload } from "./api/types";
import { OpportunityDetail } from "./components/OpportunityDetail";
import { OpportunityRadar } from "./components/OpportunityRadar";
import { PortfolioRiskPanel } from "./components/PortfolioRiskPanel";
import { WorldCupContextPanel } from "./components/WorldCupContextPanel";

export function App() {
  const [dashboard, setDashboard] = useState<DashboardPayload | null>(null);
  const [selectedOpportunityId, setSelectedOpportunityId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionState, setActionState] = useState<string | null>(null);

  useEffect(() => {
    fetchDashboard()
      .then((payload) => {
        setDashboard(payload);
        setSelectedOpportunityId(payload.opportunities[0]?.id ?? null);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  const selectedOpportunity = useMemo(
    () => dashboard?.opportunities.find((opportunity) => opportunity.id === selectedOpportunityId),
    [dashboard, selectedOpportunityId]
  );

  async function handleSimulate() {
    if (!selectedOpportunity) return;
    setActionState("Simulating...");
    try {
      await executePaperOrder(selectedOpportunity.id, 10);
      const nextDashboard = await fetchDashboard();
      setDashboard(nextDashboard);
      setActionState("Paper order executed.");
    } catch (err) {
      setActionState(err instanceof Error ? err.message : "Paper order failed.");
    }
  }

  if (error) {
    return <main className="app-shell single"><p role="alert">{error}</p></main>;
  }

  if (!dashboard) {
    return <main className="app-shell single">Loading dashboard...</main>;
  }

  return (
    <main className="app-shell">
      <WorldCupContextPanel context={dashboard.context} />
      <section className="center-workspace">
        <OpportunityRadar
          opportunities={dashboard.opportunities}
          selectedOpportunityId={selectedOpportunityId}
          onSelect={setSelectedOpportunityId}
        />
        <OpportunityDetail
          opportunity={selectedOpportunity}
          onSimulate={handleSimulate}
          actionState={actionState}
        />
      </section>
      <PortfolioRiskPanel portfolio={dashboard.portfolio} selectedOpportunity={selectedOpportunity} />
    </main>
  );
}
```

- [ ] **Step 7: Expand CSS for workstation UI**

Modify `web/src/styles.css`:

```css
:root {
  color: #172026;
  background: #eef3f7;
  font-family:
    Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
}

body {
  margin: 0;
}

button {
  font: inherit;
}

.app-shell {
  display: grid;
  grid-template-columns: minmax(260px, 0.85fr) minmax(420px, 1.35fr) minmax(280px, 0.95fr);
  gap: 12px;
  min-height: 100vh;
  padding: 12px;
  box-sizing: border-box;
}

.app-shell.single {
  display: grid;
  place-items: center;
}

.panel,
.opportunity-detail {
  min-width: 0;
  border: 1px solid #d6dee5;
  border-radius: 8px;
  background: #fbfcfd;
  padding: 16px;
}

.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
}

.panel h1,
.panel-header h1,
.opportunity-detail h2 {
  margin: 0;
  font-size: 18px;
  line-height: 1.25;
}

.center-workspace {
  display: grid;
  grid-template-rows: minmax(0, 1fr) auto;
  gap: 12px;
  min-width: 0;
}

.stack {
  display: grid;
  gap: 8px;
}

.row-card,
.opportunity {
  display: grid;
  gap: 4px;
  width: 100%;
  border: 1px solid #d8e0e7;
  border-radius: 8px;
  background: #ffffff;
  padding: 10px;
  box-sizing: border-box;
  text-align: left;
}

.opportunity {
  cursor: pointer;
}

.opportunity.selected {
  border-color: #1f6feb;
  box-shadow: inset 3px 0 0 #1f6feb;
}

.news-list {
  margin-top: 16px;
  color: #3d4b57;
  font-size: 14px;
}

.metrics {
  display: grid;
  gap: 10px;
  margin: 0;
}

.metrics div {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  border-bottom: 1px solid #e1e7ec;
  padding-bottom: 8px;
}

.metrics dt {
  color: #5f6d78;
}

.metrics dd {
  margin: 0;
  font-weight: 700;
}

.risk-preview,
.detail-empty {
  margin-top: 16px;
  display: grid;
  gap: 6px;
}

.primary-action {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  border: 0;
  border-radius: 8px;
  background: #1f6feb;
  color: white;
  padding: 10px 12px;
  cursor: pointer;
}

@media (max-width: 980px) {
  .app-shell {
    grid-template-columns: 1fr;
  }
}
```

- [ ] **Step 8: Run frontend tests**

Run from `web/`:

```bash
npm test
```

Expected: all tests pass.

- [ ] **Step 9: Run frontend build**

Run from `web/`:

```bash
npm run build
```

Expected: build succeeds.

- [ ] **Step 10: Commit**

```bash
git add web/src/components/WorldCupContextPanel.tsx web/src/components/OpportunityRadar.tsx web/src/components/OpportunityDetail.tsx web/src/components/PortfolioRiskPanel.tsx web/src/components/OpportunityRadar.test.tsx web/src/App.tsx web/src/styles.css
git commit -m "feat: build three column dashboard"
```

## Task 9: Repo Documentation and Final Verification

**Files:**
- Modify: `README.md`
- Modify: `.gitignore`

- [ ] **Step 1: Update repo README**

Modify `README.md`:

```markdown
# Polymarket World Cup Assistant

Local paper-mode assistant for reviewing World Cup-related Polymarket opportunities, portfolio risk, and tournament context.

## Structure

- `service/` - FastAPI backend with seed data, signal engine, paper portfolio, and risk checks.
- `web/` - React/Vite frontend with the three-column dashboard.
- `docs/superpowers/specs/` - approved design specs.
- `docs/superpowers/plans/` - implementation plans.

## Backend

```bash
cd service
uv run pytest
uv run uvicorn app.main:app --reload --port 8000
```

## Frontend

```bash
cd web
npm install
npm test
npm run build
npm run dev
```

The frontend dev server proxies `/api` to `http://127.0.0.1:8000`.
```

- [ ] **Step 2: Update gitignore**

Modify `.gitignore`:

```gitignore
__pycache__/
.pytest_cache/
.ruff_cache/
.venv/
dist/
node_modules/
web/dist/
web/node_modules/
*.pyc
.DS_Store
```

- [ ] **Step 3: Run backend tests**

Run from `service/`:

```bash
uv run pytest
```

Expected: all backend tests pass.

- [ ] **Step 4: Run backend lint**

Run from `service/`:

```bash
uv run ruff check .
```

Expected: no lint errors.

- [ ] **Step 5: Run frontend tests**

Run from `web/`:

```bash
npm test
```

Expected: all frontend tests pass.

- [ ] **Step 6: Run frontend build**

Run from `web/`:

```bash
npm run build
```

Expected: build succeeds.

- [ ] **Step 7: Run app locally**

Terminal 1 from `service/`:

```bash
uv run uvicorn app.main:app --reload --port 8000
```

Terminal 2 from `web/`:

```bash
npm run dev
```

Open `http://127.0.0.1:5173`.

Expected:

- Left column shows seeded World Cup matches and news.
- Center column shows ranked opportunities and a detail panel.
- Right column shows paper bankroll and risk preview.
- Clicking "Simulate order" executes a paper order and updates used capital after refresh.

- [ ] **Step 8: Commit**

```bash
git add README.md .gitignore
git commit -m "docs: add local development instructions"
```

## Plan Self-Review

- Spec coverage: The plan covers local app shape, `service/` backend, `web/` frontend, Polymarket-first seeded market data, World Cup context, opportunity radar, paper portfolio, hard risk checks, stale-data blocking, paper order execution, and three-column UI.
- Scope control: Live Polymarket ingestion, wallet signing, automatic trading, multi-user support, cloud deployment, and rich football modeling remain outside the implementation scope.
- Filler-text scan: The plan contains no unresolved filler steps.
- Type consistency: Backend snake_case response fields are mirrored in frontend types. `Opportunity`, `PaperOrder`, `RiskReport`, and portfolio fields are named consistently across tasks.
