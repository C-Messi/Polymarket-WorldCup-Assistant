import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { App } from "./App";

const dashboardPayload = {
  context: {
    teams: [],
    matches: [
      {
        id: "match-1",
        stage_id: "group",
        home_team_id: "arg",
        away_team_id: "fra",
        start_time: "2026-06-14T19:00:00Z",
        status: "scheduled",
        score: null
      }
    ],
    stages: [],
    news: []
  },
  markets: [],
  snapshots: [],
  opportunities: [
    {
      id: "opp-1",
      market_id: "m-1",
      outcome_id: "yes",
      side: "buy",
      signal_types: ["liquidity"],
      current_price: 0.55,
      reference_range: [0.5, 0.6],
      edge_score: 0.2,
      liquidity_score: 0.7,
      risk_flags: [],
      context_tags: ["match"],
      evidence: ["Liquid market"],
      data_captured_at: "2026-06-12T08:00:00Z"
    }
  ],
  portfolio: {
    bankroll: 1000,
    used_capital: 0,
    current_value: 0,
    max_loss: 0,
    position_count: 0
  }
};

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL) => {
      const url = input.toString();
      if (url === "/api/refresh") {
        return {
          ok: true,
          json: async () => ({
            status: "ok",
            mode: "live",
            market_count: 3,
            snapshot_count: 3,
            news_count: 2,
            warnings: []
          })
        };
      }
      return {
        ok: true,
        json: async () => dashboardPayload
      };
    })
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

test("renders loaded dashboard data", async () => {
  render(<App />);

  expect(await screen.findByText("World Cup")).toBeInTheDocument();
  expect(screen.getByText("1 matches")).toBeInTheDocument();
  expect(screen.getByText("Bankroll")).toBeInTheDocument();
  expect(screen.getByText("$1000")).toBeInTheDocument();
});

test("refreshes live data before rendering the dashboard", async () => {
  const fetchMock = vi.mocked(fetch);

  render(<App />);

  expect(await screen.findByText("Live data: live")).toBeInTheDocument();
  expect(fetchMock).toHaveBeenNthCalledWith(1, "/api/refresh", { method: "POST" });
  expect(fetchMock).toHaveBeenNthCalledWith(2, "/api/dashboard");
});
