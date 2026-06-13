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


class InMemoryRepository:
    def __init__(self) -> None:
        self._markets: dict[str, Market] = {}
        self._snapshots: dict[str, PriceSnapshot] = {}
        self._teams: dict[str, Team] = {}
        self._matches: dict[str, Match] = {}
        self._stages: dict[str, TournamentStage] = {}
        self._news: dict[str, NewsItem] = {}

    def replace_markets(self, markets: list[Market]) -> None:
        self._markets = {market.id: market for market in markets}

    def replace_snapshots(self, snapshots: list[PriceSnapshot]) -> None:
        self._snapshots = {snapshot.market_id: snapshot for snapshot in snapshots}

    def replace_teams(self, teams: list[Team]) -> None:
        self._teams = {team.id: team for team in teams}

    def replace_matches(self, matches: list[Match]) -> None:
        self._matches = {match.id: match for match in matches}

    def replace_stages(self, stages: list[TournamentStage]) -> None:
        self._stages = {stage.id: stage for stage in stages}

    def replace_news(self, news_items: list[NewsItem]) -> None:
        self._news = {item.id: item for item in news_items}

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

    def list_markets(self) -> list[Market]:
        return list(self._markets.values())

    def get_market(self, market_id: str) -> Market:
        return self._markets[market_id]

    def latest_snapshot(self, market_id: str) -> PriceSnapshot:
        return self._snapshots[market_id]

    def list_snapshots(self) -> list[PriceSnapshot]:
        return list(self._snapshots.values())

    def list_teams(self) -> list[Team]:
        return list(self._teams.values())

    def list_matches(self) -> list[Match]:
        return list(self._matches.values())

    def list_stages(self) -> list[TournamentStage]:
        return list(self._stages.values())

    def list_news(self) -> list[NewsItem]:
        return list(self._news.values())
