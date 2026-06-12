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
