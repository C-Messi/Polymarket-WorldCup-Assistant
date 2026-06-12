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
