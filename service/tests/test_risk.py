from app.domain.models import PaperPosition, RiskRule
from app.domain.seed_data import build_seed_repository
from app.risk import PaperPortfolio, calculate_risk_report


def test_risk_report_blocks_order_above_max_loss() -> None:
    repo = build_seed_repository()
    rules = RiskRule(
        bankroll=1_000,
        max_loss_per_order=50,
        max_investment_per_market=200,
        max_exposure_per_match=300,
        max_exposure_per_team=300,
    )
    portfolio = PaperPortfolio(rules=rules)

    market = repo.get_market("m-arg-fra-winner")
    report = calculate_risk_report(portfolio=portfolio, market=market, price=0.5, size=150)

    assert report.allowed is False
    assert any(check.rule == "max_loss_per_order" and not check.passed for check in report.checks)


def test_risk_report_allows_small_order() -> None:
    repo = build_seed_repository()
    rules = RiskRule(
        bankroll=1_000,
        max_loss_per_order=100,
        max_investment_per_market=200,
        max_exposure_per_match=300,
        max_exposure_per_team=300,
    )
    portfolio = PaperPortfolio(rules=rules)

    market = repo.get_market("m-arg-fra-winner")
    report = calculate_risk_report(portfolio=portfolio, market=market, price=0.5, size=100)

    assert report.allowed is True
    assert all(check.passed for check in report.checks)


def test_portfolio_summary_includes_existing_position_value() -> None:
    rules = RiskRule(
        bankroll=1_000,
        max_loss_per_order=100,
        max_investment_per_market=200,
        max_exposure_per_match=300,
        max_exposure_per_team=300,
    )
    portfolio = PaperPortfolio(rules=rules)
    portfolio.positions.append(
        PaperPosition(
            market_id="m-arg-fra-winner",
            outcome_id="arg",
            quantity=10,
            cost_basis=5,
            current_value=6,
            max_loss=5,
        )
    )

    summary = portfolio.summary()

    assert summary["bankroll"] == 1_000
    assert summary["position_count"] == 1
    assert summary["current_value"] == 6
