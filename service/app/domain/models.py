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
    related_match_ids: list[str] = Field(default_factory=list)
    related_team_ids: list[str] = Field(default_factory=list)
    realized_pnl: float = 0
    unrealized_pnl: float = 0
