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
