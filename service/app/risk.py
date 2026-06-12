from pydantic import BaseModel, Field

from app.domain.models import Market, PaperPosition, RiskCheck, RiskReport, RiskRule


class PaperPortfolio(BaseModel):
    rules: RiskRule = Field(
        default_factory=lambda: RiskRule(
            bankroll=1_000,
            max_loss_per_order=100,
            max_investment_per_market=250,
            max_exposure_per_match=350,
            max_exposure_per_team=350,
        )
    )
    positions: list[PaperPosition] = Field(default_factory=list)

    def market_exposure(self, market_id: str) -> float:
        return sum(position.max_loss for position in self.positions if position.market_id == market_id)

    def match_exposure(self, match_ids: list[str]) -> float:
        match_set = set(match_ids)
        return sum(
            position.max_loss
            for position in self.positions
            if match_set.intersection(position.related_match_ids)
        )

    def team_exposure(self, team_ids: list[str]) -> float:
        team_set = set(team_ids)
        return sum(
            position.max_loss
            for position in self.positions
            if team_set.intersection(position.related_team_ids)
        )

    def summary(self) -> dict[str, float | int]:
        return {
            "bankroll": self.rules.bankroll,
            "used_capital": sum(position.cost_basis for position in self.positions),
            "current_value": sum(position.current_value for position in self.positions),
            "max_loss": sum(position.max_loss for position in self.positions),
            "position_count": len(self.positions),
        }


def _check(rule: str, current: float, projected: float, limit: float) -> RiskCheck:
    passed = projected <= limit
    return RiskCheck(
        rule=rule,
        passed=passed,
        current=current,
        projected=projected,
        limit=limit,
        message=(
            f"{rule} passes: projected {projected:.2f} <= {limit:.2f}"
            if passed
            else f"{rule} fails: projected {projected:.2f} > {limit:.2f}"
        ),
    )


def calculate_risk_report(
    portfolio: PaperPortfolio,
    market: Market,
    price: float,
    size: float,
) -> RiskReport:
    order_loss = price * size
    market_current = portfolio.market_exposure(market.id)
    match_current = portfolio.match_exposure(market.related_match_ids)
    team_current = portfolio.team_exposure(market.related_team_ids)

    checks = [
        _check("max_loss_per_order", 0, order_loss, portfolio.rules.max_loss_per_order),
        _check(
            "max_investment_per_market",
            market_current,
            market_current + order_loss,
            portfolio.rules.max_investment_per_market,
        ),
        _check(
            "max_exposure_per_match",
            match_current,
            match_current + order_loss,
            portfolio.rules.max_exposure_per_match,
        ),
        _check(
            "max_exposure_per_team",
            team_current,
            team_current + order_loss,
            portfolio.rules.max_exposure_per_team,
        ),
    ]

    return RiskReport(
        allowed=all(check.passed for check in checks),
        checks=checks,
        stress_scenarios=[
            "Popular team wins tournament: review correlated team exposure.",
            "Selected match resolves against position: max loss equals order cost.",
        ],
    )
