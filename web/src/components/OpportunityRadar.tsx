import { Radar } from "lucide-react";
import type { Opportunity } from "../api/types";

type Props = {
  opportunities: Opportunity[];
  selectedOpportunityId: string | null;
  onSelect: (opportunityId: string) => void;
};

export function OpportunityRadar({ opportunities, selectedOpportunityId, onSelect }: Props) {
  return (
    <section className="panel radar-panel">
      <div className="panel-header">
        <h1>Opportunity Radar</h1>
        <Radar aria-hidden="true" size={20} />
      </div>
      <div className="stack">
        {opportunities.map((opportunity) => (
          <button
            className={opportunity.id === selectedOpportunityId ? "opportunity selected" : "opportunity"}
            key={opportunity.id}
            type="button"
            onClick={() => onSelect(opportunity.id)}
          >
            <span>{opportunity.id}</span>
            <strong>{Math.round(opportunity.edge_score * 100)} edge</strong>
            <small>
              {opportunity.side.toUpperCase()} @ {opportunity.current_price.toFixed(2)}
            </small>
          </button>
        ))}
      </div>
    </section>
  );
}
