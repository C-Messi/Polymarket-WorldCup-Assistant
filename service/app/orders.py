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
            related_match_ids=market.related_match_ids,
            related_team_ids=market.related_team_ids,
        )
    )
    return order
