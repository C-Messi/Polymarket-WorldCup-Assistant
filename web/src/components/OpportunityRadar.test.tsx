import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import type { Opportunity } from "../api/types";
import { OpportunityRadar } from "./OpportunityRadar";

const opportunities: Opportunity[] = [
  {
    id: "opp-a",
    market_id: "m-a",
    outcome_id: "yes",
    side: "buy",
    signal_types: ["market-structure"],
    current_price: 0.42,
    reference_range: [0.4, 0.5],
    edge_score: 0.3,
    liquidity_score: 0.8,
    risk_flags: [],
    context_tags: ["match"],
    evidence: ["Good structure"],
    data_captured_at: "2026-06-12T08:00:00Z"
  }
];

test("selects an opportunity", async () => {
  const onSelect = vi.fn();
  render(
    <OpportunityRadar
      opportunities={opportunities}
      selectedOpportunityId={null}
      onSelect={onSelect}
    />
  );

  await userEvent.click(screen.getByRole("button", { name: /opp-a/i }));

  expect(onSelect).toHaveBeenCalledWith("opp-a");
});
