import type { Opportunity, PortfolioSummary } from "../api/types";

type Props = {
  portfolio: PortfolioSummary;
  selectedOpportunity: Opportunity | undefined;
};

export function PortfolioRiskPanel({ portfolio, selectedOpportunity }: Props) {
  const projectedLoss = selectedOpportunity ? selectedOpportunity.current_price * 10 : 0;

  return (
    <section className="panel risk-panel">
      <div className="panel-header">
        <h1>Portfolio Risk</h1>
        <span>Paper</span>
      </div>
      <dl className="metrics">
        <div>
          <dt>Bankroll</dt>
          <dd>${portfolio.bankroll.toFixed(0)}</dd>
        </div>
        <div>
          <dt>Used</dt>
          <dd>${portfolio.used_capital.toFixed(2)}</dd>
        </div>
        <div>
          <dt>Max loss</dt>
          <dd>${portfolio.max_loss.toFixed(2)}</dd>
        </div>
      </dl>
      <div className="risk-preview">
        <strong>Selected order preview</strong>
        <span>${projectedLoss.toFixed(2)} paper max loss at size 10</span>
      </div>
    </section>
  );
}
