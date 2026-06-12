import { Play } from "lucide-react";
import type { Opportunity } from "../api/types";

type Props = {
  opportunity: Opportunity | undefined;
  onSimulate: () => void;
  actionState: string | null;
};

export function OpportunityDetail({ opportunity, onSimulate, actionState }: Props) {
  if (!opportunity) {
    return <div className="detail-empty">Select an opportunity</div>;
  }

  return (
    <aside className="opportunity-detail">
      <h2>{opportunity.id}</h2>
      <p>
        Price {opportunity.current_price.toFixed(2)} · Range{" "}
        {opportunity.reference_range[0].toFixed(2)}-
        {opportunity.reference_range[1].toFixed(2)}
      </p>
      <ul>
        {opportunity.evidence.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
      <button className="primary-action" type="button" onClick={onSimulate}>
        <Play aria-hidden="true" size={16} />
        Simulate order
      </button>
      {actionState ? <p role="status">{actionState}</p> : null}
    </aside>
  );
}
