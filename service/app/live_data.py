from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from typing import Protocol
from xml.etree import ElementTree

import httpx
from pydantic import BaseModel

from app.domain.models import Market, NewsItem, Outcome, PriceSnapshot
from app.market_data import InMemoryRepository


GAMMA_MARKETS_URL = "https://gamma-api.polymarket.com/markets"
DEFAULT_NEWS_FEEDS = [
    ("espn", "https://www.espn.com/espn/rss/soccer/news"),
    ("guardian-football", "https://www.theguardian.com/football/rss"),
]

TEAM_KEYWORDS = {
    "arg": ["argentina"],
    "fra": ["france"],
    "bra": ["brazil"],
    "eng": ["england"],
    "ger": ["germany"],
    "esp": ["spain"],
    "por": ["portugal"],
    "ned": ["netherlands"],
    "usa": ["usa", "united states", "usmnt"],
    "mex": ["mexico"],
    "can": ["canada"],
}
WORLD_CUP_TERMS = ("world cup", "fifa", "2026 world cup")
NEWS_IMPACT_TERMS = (
    "world cup",
    "fifa",
    "tournament",
    "squad",
    "injury",
    "camp",
    "lineup",
    "qualification",
)


class MarketProvider(Protocol):
    def fetch(self) -> tuple[list[Market], list[PriceSnapshot], list[str]]:
        ...


class NewsProvider(Protocol):
    def fetch(self) -> tuple[list[NewsItem], list[str]]:
        ...


class LiveRefreshResult(BaseModel):
    status: str
    mode: str
    market_count: int
    snapshot_count: int
    news_count: int
    warnings: list[str]


class PolymarketDataProvider:
    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client

    def fetch(self) -> tuple[list[Market], list[PriceSnapshot], list[str]]:
        params = {
            "active": "true",
            "closed": "false",
            "limit": "100",
            "order": "volume",
            "ascending": "false",
        }
        if self._client is None:
            with httpx.Client(timeout=10) as client:
                response = client.get(GAMMA_MARKETS_URL, params=params)
        else:
            response = self._client.get(GAMMA_MARKETS_URL, params=params)
        response.raise_for_status()
        payload = response.json()
        if isinstance(payload, dict):
            payload = payload.get("markets", payload.get("data", []))
        if not isinstance(payload, list):
            raise ValueError("Polymarket response did not contain a market list")
        return self.normalize_markets(payload)

    @staticmethod
    def normalize_markets(payload: list[dict[str, object]]) -> tuple[
        list[Market], list[PriceSnapshot], list[str]
    ]:
        markets: list[Market] = []
        snapshots: list[PriceSnapshot] = []
        warnings: list[str] = []

        for index, item in enumerate(payload):
            try:
                if not _is_world_cup_market(item):
                    continue

                raw_id = _text(item.get("id") or item.get("conditionId") or item.get("slug"))
                title = _text(item.get("question") or item.get("title") or item.get("slug"))
                if not raw_id or not title:
                    raise ValueError("missing id or title")

                outcomes = _parse_string_list(item.get("outcomes"))
                prices = _parse_float_list(item.get("outcomePrices"))
                if not outcomes or not prices:
                    raise ValueError("missing outcomes or prices")

                price = _valid_probability(min(prices[0], 0.98))
                market_id = f"pm-{raw_id}"
                ask = _valid_probability(min(0.99, price + 0.01))
                captured_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
                related_team_ids = _related_team_ids(_market_search_text(item))

                market = Market(
                    id=market_id,
                    title=title,
                    event=_event_title(item),
                    outcomes=[
                        Outcome(id=f"{market_id}-{outcome_index}", name=outcome)
                        for outcome_index, outcome in enumerate(outcomes)
                    ],
                    close_time=_text(item.get("endDate") or item.get("end_date")) or captured_at,
                    volume=_float_value(item.get("volume")),
                    liquidity=_float_value(item.get("liquidity")),
                    status=_market_status(item),
                    world_cup_tags=["world-cup"],
                    related_team_ids=related_team_ids,
                )
                snapshot = PriceSnapshot(
                    market_id=market_id,
                    captured_at=captured_at,
                    bid=price,
                    ask=ask,
                    mid=price,
                    spread=round(ask - price, 4),
                    order_book_summary=f"Polymarket implied probability {price * 100:.1f}%",
                    source="polymarket",
                )
                markets.append(market)
                snapshots.append(snapshot)
            except (TypeError, ValueError) as exc:
                warnings.append(f"Skipped Polymarket market at index {index}: {exc}")

        return markets, snapshots, warnings


class NewsDataProvider:
    def __init__(
        self,
        feeds: list[tuple[str, str]] | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        self._feeds = feeds or DEFAULT_NEWS_FEEDS
        self._client = client

    def fetch(self) -> tuple[list[NewsItem], list[str]]:
        all_news: list[NewsItem] = []
        warnings: list[str] = []
        for source, url in self._feeds:
            try:
                if self._client is None:
                    with httpx.Client(timeout=10, follow_redirects=True) as client:
                        response = client.get(url)
                else:
                    response = self._client.get(url)
                response.raise_for_status()
                news, feed_warnings = self.normalize_rss(response.text, source=source)
                all_news.extend(news)
                warnings.extend(feed_warnings)
            except (httpx.HTTPError, ElementTree.ParseError, ValueError) as exc:
                warnings.append(f"Failed to fetch news feed {source}: {exc}")
        return all_news[:20], warnings

    @staticmethod
    def normalize_rss(xml_text: str, source: str) -> tuple[list[NewsItem], list[str]]:
        root = ElementTree.fromstring(xml_text)
        news_items: list[NewsItem] = []
        warnings: list[str] = []
        safe_source = re.sub(r"[^a-z0-9-]+", "-", source.lower()).strip("-") or "feed"

        for index, item in enumerate(root.findall(".//item")):
            title = _element_text(item, "title")
            description = _element_text(item, "description")
            if not title:
                warnings.append(f"Skipped news item at index {index}: missing title")
                continue

            search_text = f"{title} {description}".lower()
            impact_tags = ["world-cup"] if any(term in search_text for term in NEWS_IMPACT_TERMS) else []
            news_items.append(
                NewsItem(
                    id=f"news-{safe_source}-{index}",
                    source=source,
                    published_at=_rss_timestamp(_element_text(item, "pubDate")),
                    summary=title,
                    related_team_ids=_related_team_ids(search_text),
                    impact_tags=impact_tags,
                    confidence=0.6 if impact_tags else 0.4,
                )
            )

        return news_items, warnings


def refresh_live_data(
    repo: InMemoryRepository,
    market_provider: MarketProvider,
    news_provider: NewsProvider,
) -> LiveRefreshResult:
    snapshot = repo.snapshot()
    warnings: list[str] = []

    try:
        markets, snapshots, market_warnings = market_provider.fetch()
        warnings.extend(market_warnings)
        if not markets or not snapshots:
            repo.restore(snapshot)
            warnings.append("Live refresh returned no usable Polymarket markets")
            return _refresh_result("degraded", "seed", repo, warnings)

        news, news_warnings = news_provider.fetch()
        warnings.extend(news_warnings)

        repo.replace_markets(markets)
        repo.replace_snapshots(snapshots)
        if news:
            repo.replace_news(news)
        return _refresh_result("ok", "live", repo, warnings)
    except Exception as exc:
        repo.restore(snapshot)
        warnings.append(str(exc))
        return _refresh_result("degraded", "seed", repo, warnings)


def _refresh_result(
    status: str,
    mode: str,
    repo: InMemoryRepository,
    warnings: list[str],
) -> LiveRefreshResult:
    return LiveRefreshResult(
        status=status,
        mode=mode,
        market_count=len(repo.list_markets()),
        snapshot_count=len(repo.list_snapshots()),
        news_count=len(repo.list_news()),
        warnings=warnings,
    )


def _is_world_cup_market(item: dict[str, object]) -> bool:
    text = _market_search_text(item)
    return any(term in text for term in WORLD_CUP_TERMS) or bool(_related_team_ids(text))


def _market_search_text(item: dict[str, object]) -> str:
    parts = [
        _text(item.get("question")),
        _text(item.get("title")),
        _text(item.get("slug")),
        _event_title(item),
    ]
    return " ".join(parts).lower()


def _event_title(item: dict[str, object]) -> str:
    event = item.get("event")
    if isinstance(event, dict):
        title = _text(event.get("title") or event.get("name") or event.get("slug"))
        if title:
            return title
    return _text(item.get("eventTitle") or item.get("event_title")) or "Polymarket"


def _market_status(item: dict[str, object]) -> str:
    if bool(item.get("resolved")):
        return "resolved"
    if bool(item.get("closed")):
        return "closed"
    if item.get("active") is False:
        return "stale"
    return "open"


def _related_team_ids(text: str) -> list[str]:
    return [
        team_id
        for team_id, keywords in TEAM_KEYWORDS.items()
        if any(keyword in text for keyword in keywords)
    ]


def _parse_string_list(value: object) -> list[str]:
    raw_items = _parse_json_list(value)
    return [str(item).strip() for item in raw_items if str(item).strip()]


def _parse_float_list(value: object) -> list[float]:
    raw_items = _parse_json_list(value)
    return [_float_value(item) for item in raw_items]


def _parse_json_list(value: object) -> list[object]:
    if isinstance(value, str):
        decoded = json.loads(value)
        if not isinstance(decoded, list):
            raise ValueError("expected JSON list")
        return decoded
    if isinstance(value, list):
        return value
    raise ValueError("expected list")


def _valid_probability(value: float) -> float:
    if value <= 0 or value >= 1:
        raise ValueError("probability outside 0-1 range")
    return round(value, 4)


def _float_value(value: object) -> float:
    if value is None or value == "":
        return 0.0
    return float(value)


def _text(value: object) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _element_text(element: ElementTree.Element, tag: str) -> str:
    child = element.find(tag)
    if child is None or child.text is None:
        return ""
    return child.text.strip()


def _rss_timestamp(value: str) -> str:
    if not value:
        return datetime.now(UTC).isoformat().replace("+00:00", "Z")
    try:
        parsed = datetime.strptime(value, "%a, %d %b %Y %H:%M:%S %Z").replace(tzinfo=UTC)
        return parsed.isoformat().replace("+00:00", "Z")
    except ValueError:
        return value
