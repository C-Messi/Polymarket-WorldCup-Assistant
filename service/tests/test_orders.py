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
        max_snapshot_age_minutes=10_000_000,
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
