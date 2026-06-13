import { useEffect, useMemo, useState } from "react";
import { executePaperOrder, fetchDashboard, refreshLiveData } from "./api/client";
import type { DashboardPayload, RefreshResult } from "./api/types";
import { OpportunityDetail } from "./components/OpportunityDetail";
import { OpportunityRadar } from "./components/OpportunityRadar";
import { PortfolioRiskPanel } from "./components/PortfolioRiskPanel";
import { WorldCupContextPanel } from "./components/WorldCupContextPanel";

export function App() {
  const [dashboard, setDashboard] = useState<DashboardPayload | null>(null);
  const [refreshResult, setRefreshResult] = useState<RefreshResult | null>(null);
  const [selectedOpportunityId, setSelectedOpportunityId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionState, setActionState] = useState<string | null>(null);

  useEffect(() => {
    refreshLiveData()
      .then((result) => {
        setRefreshResult(result);
        return fetchDashboard();
      })
      .then((payload) => {
        setDashboard(payload);
        setSelectedOpportunityId(payload.opportunities[0]?.id ?? null);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  const selectedOpportunity = useMemo(
    () => dashboard?.opportunities.find((opportunity) => opportunity.id === selectedOpportunityId),
    [dashboard, selectedOpportunityId]
  );

  async function handleSimulate() {
    if (!selectedOpportunity) return;
    setActionState("Simulating...");
    try {
      await executePaperOrder(selectedOpportunity.id, 10);
      const nextDashboard = await fetchDashboard();
      setDashboard(nextDashboard);
      setActionState("Paper order executed.");
    } catch (err) {
      setActionState(err instanceof Error ? err.message : "Paper order failed.");
    }
  }

  if (error) {
    return (
      <main className="app-shell single">
        <p role="alert">{error}</p>
      </main>
    );
  }

  if (!dashboard) {
    return <main className="app-shell single">Loading dashboard...</main>;
  }

  return (
    <main className="app-shell">
      <WorldCupContextPanel context={dashboard.context} />
      <section className="center-workspace">
        {refreshResult && (
          <div className={refreshResult.mode === "live" ? "refresh-status live" : "refresh-status seed"}>
            <span>Live data: {refreshResult.mode}</span>
            <small>
              {refreshResult.market_count} markets · {refreshResult.news_count} news
            </small>
          </div>
        )}
        <OpportunityRadar
          opportunities={dashboard.opportunities}
          selectedOpportunityId={selectedOpportunityId}
          onSelect={setSelectedOpportunityId}
        />
        <OpportunityDetail
          opportunity={selectedOpportunity}
          onSimulate={handleSimulate}
          actionState={actionState}
        />
      </section>
      <PortfolioRiskPanel portfolio={dashboard.portfolio} selectedOpportunity={selectedOpportunity} />
    </main>
  );
}
