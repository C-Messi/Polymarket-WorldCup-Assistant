from app.domain.models import (
    Market,
    Match,
    NewsItem,
    Outcome,
    PriceSnapshot,
    Team,
    TournamentStage,
)
from app.market_data import InMemoryRepository


def build_seed_repository() -> InMemoryRepository:
    repo = InMemoryRepository()

    repo.replace_teams(
        [
            Team(id="arg", name="Argentina", group="A", aliases=["ARG"]),
            Team(id="fra", name="France", group="B", aliases=["FRA"]),
            Team(id="bra", name="Brazil", group="C", aliases=["BRA"]),
            Team(id="eng", name="England", group="D", aliases=["ENG"]),
        ]
    )
    repo.replace_stages(
        [
            TournamentStage(
                id="group",
                name="Group Stage",
                start_time="2026-06-11T00:00:00Z",
                end_time="2026-06-27T00:00:00Z",
                status="active",
            ),
            TournamentStage(
                id="knockout",
                name="Knockout Stage",
                start_time="2026-06-28T00:00:00Z",
                end_time="2026-07-19T00:00:00Z",
                status="upcoming",
            ),
        ]
    )
    repo.replace_matches(
        [
            Match(
                id="match-arg-fra",
                stage_id="group",
                home_team_id="arg",
                away_team_id="fra",
                start_time="2026-06-14T19:00:00Z",
                status="scheduled",
            ),
            Match(
                id="match-bra-eng",
                stage_id="group",
                home_team_id="bra",
                away_team_id="eng",
                start_time="2026-06-15T22:00:00Z",
                status="scheduled",
            ),
        ]
    )
    repo.replace_markets(
        [
            Market(
                id="m-arg-fra-winner",
                title="Argentina vs France winner",
                event="World Cup group match",
                outcomes=[Outcome(id="arg", name="Argentina"), Outcome(id="fra", name="France")],
                close_time="2026-06-14T19:00:00Z",
                volume=125000,
                liquidity=42000,
                status="open",
                world_cup_tags=["match", "group"],
                related_match_ids=["match-arg-fra"],
                related_team_ids=["arg", "fra"],
            ),
            Market(
                id="m-bra-eng-winner",
                title="Brazil vs England winner",
                event="World Cup group match",
                outcomes=[Outcome(id="bra", name="Brazil"), Outcome(id="eng", name="England")],
                close_time="2026-06-15T22:00:00Z",
                volume=98000,
                liquidity=35000,
                status="open",
                world_cup_tags=["match", "group"],
                related_match_ids=["match-bra-eng"],
                related_team_ids=["bra", "eng"],
            ),
            Market(
                id="m-arg-advance",
                title="Argentina to advance from group",
                event="World Cup group qualification",
                outcomes=[Outcome(id="yes", name="Yes"), Outcome(id="no", name="No")],
                close_time="2026-06-27T00:00:00Z",
                volume=76000,
                liquidity=28000,
                status="open",
                world_cup_tags=["team", "group"],
                related_team_ids=["arg"],
            ),
        ]
    )
    repo.replace_snapshots(
        [
            PriceSnapshot(
                market_id="m-arg-fra-winner",
                captured_at="2026-06-12T08:00:00Z",
                bid=0.47,
                ask=0.51,
                mid=0.49,
                spread=0.04,
                order_book_summary="$8.5k within 4c",
                source="seed",
            ),
            PriceSnapshot(
                market_id="m-bra-eng-winner",
                captured_at="2026-06-12T08:00:00Z",
                bid=0.55,
                ask=0.59,
                mid=0.57,
                spread=0.04,
                order_book_summary="$7.1k within 4c",
                source="seed",
            ),
            PriceSnapshot(
                market_id="m-arg-advance",
                captured_at="2026-06-12T08:00:00Z",
                bid=0.66,
                ask=0.70,
                mid=0.68,
                spread=0.04,
                order_book_summary="$5.4k within 4c",
                source="seed",
            ),
        ]
    )
    repo.replace_news(
        [
            NewsItem(
                id="news-arg-training",
                source="seed",
                published_at="2026-06-12T07:30:00Z",
                summary="Argentina completed training with no new availability concerns.",
                related_team_ids=["arg"],
                related_match_ids=["match-arg-fra"],
                related_market_ids=["m-arg-fra-winner", "m-arg-advance"],
                impact_tags=["availability"],
                confidence=0.7,
            )
        ]
    )
    return repo
