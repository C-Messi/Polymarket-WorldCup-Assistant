from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.domain.seed_data import build_seed_repository
from app.live_data import NewsDataProvider, PolymarketDataProvider, refresh_live_data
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
def refresh() -> dict[str, object]:
    result = refresh_live_data(repo, PolymarketDataProvider(), NewsDataProvider())
    return result.model_dump()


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
