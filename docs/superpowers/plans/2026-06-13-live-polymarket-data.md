# Live Polymarket Data Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the app's mock-first market and news data with live Polymarket market data plus lightweight public news context while preserving existing API contracts.

**Architecture:** Keep `InMemoryRepository` as the serving store and `build_seed_repository()` as deterministic fallback/test data. Add provider classes for Polymarket and RSS/news normalization, then add a refresh orchestrator that swaps repository data only after a valid live batch is available.

**Tech Stack:** FastAPI, Pydantic, httpx, pytest, existing React/Vite frontend.

---

## File Structure

- Create `service/app/live_data.py`: provider result models, Polymarket normalization, news normalization, and refresh orchestration.
- Modify `service/app/market_data.py`: add a small `RepositorySnapshot` helper so failed refreshes can preserve existing data without reaching into private fields.
- Modify `service/app/api.py`: call live refresh from `/api/refresh` and return refresh metadata.
- Modify `service/tests/test_live_data.py`: provider and refresh orchestration tests using fake payloads and injected clients.
- Modify `service/tests/test_api.py`: assert `/api/refresh` returns structured refresh metadata.
- Modify `README.md`: document live refresh behavior and fallback.

## Task 1: Repository Snapshot Support

**Files:**
- Modify: `service/app/market_data.py`
- Test: `service/tests/test_live_data.py`

- [ ] **Step 1: Write failing repository preservation test**

Add this test to `service/tests/test_live_data.py`:

```python
from app.domain.seed_data import build_seed_repository


def test_repository_snapshot_can_restore_seed_data() -> None:
    repo = build_seed_repository()
    snapshot = repo.snapshot()

    repo.replace_markets([])
    repo.replace_snapshots([])
    repo.restore(snapshot)

    assert repo.list_markets()
    assert repo.list_snapshots()
```

- [ ] **Step 2: Run test and verify it fails**

Run: `uv run pytest service/tests/test_live_data.py::test_repository_snapshot_can_restore_seed_data -q`

Expected: FAIL because `InMemoryRepository` has no `snapshot` method.

- [ ] **Step 3: Implement repository snapshot support**

Update `service/app/market_data.py` with:

```python
from dataclasses import dataclass

from app.domain.models import Market, Match, NewsItem, PriceSnapshot, Team, TournamentStage


@dataclass(frozen=True)
class RepositorySnapshot:
    markets: dict[str, Market]
    snapshots: dict[str, PriceSnapshot]
    teams: dict[str, Team]
    matches: dict[str, Match]
    stages: dict[str, TournamentStage]
    news: dict[str, NewsItem]
```

Add methods to `InMemoryRepository`:

```python
    def snapshot(self) -> RepositorySnapshot:
        return RepositorySnapshot(
            markets=dict(self._markets),
            snapshots=dict(self._snapshots),
            teams=dict(self._teams),
            matches=dict(self._matches),
            stages=dict(self._stages),
            news=dict(self._news),
        )

    def restore(self, snapshot: RepositorySnapshot) -> None:
        self._markets = dict(snapshot.markets)
        self._snapshots = dict(snapshot.snapshots)
        self._teams = dict(snapshot.teams)
        self._matches = dict(snapshot.matches)
        self._stages = dict(snapshot.stages)
        self._news = dict(snapshot.news)
```

- [ ] **Step 4: Run test and verify it passes**

Run: `uv run pytest service/tests/test_live_data.py::test_repository_snapshot_can_restore_seed_data -q`

Expected: PASS.

## Task 2: Polymarket Provider Normalization

**Files:**
- Create: `service/app/live_data.py`
- Modify: `service/tests/test_live_data.py`

- [ ] **Step 1: Write failing provider normalization test**

Add imports and test:

```python
from app.live_data import PolymarketDataProvider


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
```

- [ ] **Step 2: Run test and verify it fails**

Run: `uv run pytest service/tests/test_live_data.py::test_polymarket_provider_normalizes_world_cup_markets -q`

Expected: FAIL because `app.live_data` does not exist.

- [ ] **Step 3: Implement provider normalization**

Create `service/app/live_data.py` with typed helper functions, `LiveMarketBatch`, and `PolymarketDataProvider.normalize_markets(payload: list[dict[str, object]])`.

The implementation should:

- Match World Cup markets using lowercased `question`, `title`, `event.title`, and `slug`.
- Normalize `outcomes` from either JSON strings or lists.
- Normalize prices from `outcomePrices`, use the first outcome price, and clamp bid/ask to valid model bounds.
- Generate market IDs as `pm-{id}`.
- Generate outcome IDs as `pm-{id}-{index}`.
- Attach team IDs for Argentina, France, Brazil, England, Germany, Spain, Portugal, Netherlands, USA, Mexico, and Canada when names appear.
- Return skipped malformed entries as warning strings.

- [ ] **Step 4: Run test and verify it passes**

Run: `uv run pytest service/tests/test_live_data.py::test_polymarket_provider_normalizes_world_cup_markets -q`

Expected: PASS.

## Task 3: News Provider Normalization

**Files:**
- Modify: `service/app/live_data.py`
- Modify: `service/tests/test_live_data.py`

- [ ] **Step 1: Write failing RSS normalization test**

Add test:

```python
from app.live_data import NewsDataProvider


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
```

- [ ] **Step 2: Run test and verify it fails**

Run: `uv run pytest service/tests/test_live_data.py::test_news_provider_normalizes_rss_items_with_team_links -q`

Expected: FAIL because `NewsDataProvider` is missing.

- [ ] **Step 3: Implement RSS normalization**

Add `NewsDataProvider.normalize_rss(xml_text: str, source: str)` to `service/app/live_data.py`.

Use Python's `xml.etree.ElementTree`. For each item:

- Use `title` as summary.
- Use `pubDate` when present, otherwise current UTC ISO timestamp.
- Generate ID as `news-{source}-{index}` with normalized source characters.
- Attach team IDs by keyword matching.
- Add `world-cup` impact tag when title or description contains world cup, fifa, tournament, squad, injury, camp, lineup, or qualification.
- Skip items without title and record a warning.

- [ ] **Step 4: Run test and verify it passes**

Run: `uv run pytest service/tests/test_live_data.py::test_news_provider_normalizes_rss_items_with_team_links -q`

Expected: PASS.

## Task 4: Refresh Orchestrator

**Files:**
- Modify: `service/app/live_data.py`
- Modify: `service/tests/test_live_data.py`

- [ ] **Step 1: Write failing refresh success and failure tests**

Add fake provider classes and tests:

```python
from app.domain.models import Market, Outcome, PriceSnapshot
from app.live_data import LiveRefreshResult, refresh_live_data


class SuccessfulMarketProvider:
    def fetch(self) -> tuple[list[Market], list[PriceSnapshot], list[str]]:
        return (
            [
                Market(
                    id="pm-live",
                    title="Will France win the 2026 FIFA World Cup?",
                    event="2026 FIFA World Cup",
                    outcomes=[Outcome(id="pm-live-0", name="Yes"), Outcome(id="pm-live-1", name="No")],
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
    def fetch(self):
        return [], []


class FailingMarketProvider:
    def fetch(self):
        raise RuntimeError("network unavailable")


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
```

- [ ] **Step 2: Run tests and verify they fail**

Run: `uv run pytest service/tests/test_live_data.py::test_refresh_live_data_replaces_markets_after_valid_live_batch service/tests/test_live_data.py::test_refresh_live_data_preserves_existing_data_when_live_fetch_fails -q`

Expected: FAIL because refresh orchestration is missing.

- [ ] **Step 3: Implement refresh orchestration**

Add `LiveRefreshResult` and `refresh_live_data(repo, market_provider, news_provider)` to `service/app/live_data.py`.

Behavior:

- Take a repository snapshot before fetching.
- Fetch markets, snapshots, and news.
- If no markets or snapshots are returned, restore snapshot and return degraded seed mode.
- Replace markets and snapshots with live data.
- Replace news only when news provider returns items.
- On exceptions, restore snapshot and return degraded seed mode with warning text.

- [ ] **Step 4: Run tests and verify they pass**

Run: `uv run pytest service/tests/test_live_data.py::test_refresh_live_data_replaces_markets_after_valid_live_batch service/tests/test_live_data.py::test_refresh_live_data_preserves_existing_data_when_live_fetch_fails -q`

Expected: PASS.

## Task 5: API Refresh Integration

**Files:**
- Modify: `service/app/api.py`
- Modify: `service/tests/test_api.py`

- [ ] **Step 1: Write failing API refresh metadata test**

Update `test_api.py` refresh coverage with:

```python
def test_refresh_returns_structured_live_refresh_metadata() -> None:
    client = TestClient(app)

    response = client.post("/api/refresh")

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) >= {"status", "mode", "market_count", "snapshot_count", "news_count", "warnings"}
    assert payload["mode"] in {"live", "seed"}
    assert isinstance(payload["warnings"], list)
```

- [ ] **Step 2: Run test and verify it fails**

Run: `uv run pytest service/tests/test_api.py::test_refresh_returns_structured_live_refresh_metadata -q`

Expected: FAIL because `/api/refresh` returns only `status` and `mode`.

- [ ] **Step 3: Wire live refresh into API**

In `service/app/api.py`:

- Import `NewsDataProvider`, `PolymarketDataProvider`, and `refresh_live_data`.
- Change `/api/refresh` to call `refresh_live_data(repo, PolymarketDataProvider(), NewsDataProvider())`.
- Return `result.model_dump()`.

- [ ] **Step 4: Run test and verify it passes**

Run: `uv run pytest service/tests/test_api.py::test_refresh_returns_structured_live_refresh_metadata -q`

Expected: PASS. In restricted network environments it may return degraded seed mode, which is acceptable.

## Task 6: Documentation and Full Verification

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Document live refresh**

Update README backend section with:

```markdown
`POST /api/refresh` attempts to replace seed market data with live public Polymarket data and lightweight public news context. If external data is unavailable or malformed, the service keeps the current repository contents and returns degraded seed mode metadata instead of clearing the dashboard.
```

- [ ] **Step 2: Run backend tests**

Run: `uv run pytest`

Expected: all service tests pass.

- [ ] **Step 3: Run backend lint**

Run: `uv run ruff check .`

Expected: no lint failures.

- [ ] **Step 4: Review git diff**

Run: `git diff -- service README.md docs/superpowers/specs/2026-06-13-live-polymarket-data-design.md docs/superpowers/plans/2026-06-13-live-polymarket-data.md`

Expected: changes are limited to live data provider, API refresh, tests, README, and docs.
