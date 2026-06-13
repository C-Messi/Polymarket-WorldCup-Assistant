from app.domain.seed_data import build_seed_repository
from app.domain.models import Market, NewsItem, Outcome, PriceSnapshot
from app.live_data import LiveRefreshResult, NewsDataProvider, PolymarketDataProvider, refresh_live_data


class SuccessfulMarketProvider:
    def fetch(self) -> tuple[list[Market], list[PriceSnapshot], list[str]]:
        return (
            [
                Market(
                    id="pm-live",
                    title="Will France win the 2026 FIFA World Cup?",
                    event="2026 FIFA World Cup",
                    outcomes=[
                        Outcome(id="pm-live-0", name="Yes"),
                        Outcome(id="pm-live-1", name="No"),
                    ],
                    close_time="2026-07-19T00:00:00Z",
                    volume=100,
                    liquidity=50,
                    status="open",
                    world_cup_tags=["world-cup"],
                    related_team_ids=["fra"],
                )
            ],
            [
                PriceSnapshot(
                    market_id="pm-live",
                    captured_at="2026-06-13T00:00:00Z",
                    bid=0.40,
                    ask=0.41,
                    mid=0.405,
                    spread=0.01,
                    order_book_summary="Polymarket implied probability 40.0%",
                    source="polymarket",
                )
            ],
            [],
        )


class EmptyNewsProvider:
    def fetch(self) -> tuple[list[NewsItem], list[str]]:
        return [], []


class FailingMarketProvider:
    def fetch(self) -> tuple[list[Market], list[PriceSnapshot], list[str]]:
        raise RuntimeError("network unavailable")


def test_repository_snapshot_can_restore_seed_data() -> None:
    repo = build_seed_repository()
    snapshot = repo.snapshot()

    repo.replace_markets([])
    repo.replace_snapshots([])
    repo.restore(snapshot)

    assert repo.list_markets()
    assert repo.list_snapshots()


def test_polymarket_provider_normalizes_world_cup_markets() -> None:
    payload = [
        {
            "id": "123",
            "question": "Will Argentina win the 2026 FIFA World Cup?",
            "event": {"title": "2026 FIFA World Cup"},
            "outcomes": ["Yes", "No"],
            "outcomePrices": ["0.42", "0.58"],
            "endDate": "2026-07-19T00:00:00Z",
            "volume": "12500.5",
            "liquidity": "4300.25",
            "active": True,
            "closed": False,
            "slug": "argentina-2026-world-cup",
        },
        {
            "id": "456",
            "question": "Will it rain in New York tomorrow?",
            "outcomes": ["Yes", "No"],
            "outcomePrices": ["0.10", "0.90"],
            "endDate": "2026-06-14T00:00:00Z",
            "volume": "1",
            "liquidity": "1",
            "active": True,
            "closed": False,
            "slug": "weather-market",
        },
    ]

    markets, snapshots, warnings = PolymarketDataProvider.normalize_markets(payload)

    assert warnings == []
    assert [market.id for market in markets] == ["pm-123"]
    assert markets[0].title == "Will Argentina win the 2026 FIFA World Cup?"
    assert markets[0].event == "2026 FIFA World Cup"
    assert markets[0].outcomes[0].name == "Yes"
    assert markets[0].status == "open"
    assert "world-cup" in markets[0].world_cup_tags
    assert markets[0].related_team_ids == ["arg"]
    assert snapshots[0].market_id == "pm-123"
    assert snapshots[0].bid == 0.42
    assert snapshots[0].ask == 0.43
    assert snapshots[0].mid == 0.42
    assert snapshots[0].source == "polymarket"


def test_polymarket_provider_keeps_positive_spread_for_high_probability_market() -> None:
    payload = [
        {
            "id": "high-probability",
            "question": "Will Brazil qualify for the 2026 FIFA World Cup?",
            "event": {"title": "2026 FIFA World Cup"},
            "outcomes": ["Yes", "No"],
            "outcomePrices": ["0.995", "0.005"],
            "endDate": "2026-07-19T00:00:00Z",
            "volume": "100",
            "liquidity": "50",
            "active": True,
            "closed": False,
            "slug": "brazil-qualify-2026-world-cup",
        }
    ]

    markets, snapshots, warnings = PolymarketDataProvider.normalize_markets(payload)

    assert warnings == []
    assert markets[0].id == "pm-high-probability"
    assert snapshots[0].ask > snapshots[0].bid
    assert snapshots[0].spread >= 0


def test_news_provider_normalizes_rss_items_with_team_links() -> None:
    feed = """<?xml version="1.0" encoding="UTF-8" ?>
    <rss version="2.0">
      <channel>
        <title>Football</title>
        <item>
          <title>Argentina announces final World Cup camp</title>
          <description>Argentina confirmed its preparation plan before the tournament.</description>
          <pubDate>Sat, 13 Jun 2026 08:00:00 GMT</pubDate>
          <link>https://example.com/argentina-camp</link>
        </item>
      </channel>
    </rss>
    """

    news, warnings = NewsDataProvider.normalize_rss(feed, source="example")

    assert warnings == []
    assert len(news) == 1
    assert news[0].source == "example"
    assert news[0].summary == "Argentina announces final World Cup camp"
    assert news[0].related_team_ids == ["arg"]
    assert "world-cup" in news[0].impact_tags
    assert news[0].confidence == 0.6


def test_refresh_live_data_replaces_markets_after_valid_live_batch() -> None:
    repo = build_seed_repository()

    result = refresh_live_data(repo, SuccessfulMarketProvider(), EmptyNewsProvider())

    assert isinstance(result, LiveRefreshResult)
    assert result.status == "ok"
    assert result.mode == "live"
    assert result.market_count == 1
    assert repo.list_markets()[0].id == "pm-live"
    assert repo.list_news()


def test_refresh_live_data_preserves_existing_data_when_live_fetch_fails() -> None:
    repo = build_seed_repository()
    original_market_ids = [market.id for market in repo.list_markets()]

    result = refresh_live_data(repo, FailingMarketProvider(), EmptyNewsProvider())

    assert result.status == "degraded"
    assert result.mode == "seed"
    assert "network unavailable" in result.warnings[0]
    assert [market.id for market in repo.list_markets()] == original_market_ids
