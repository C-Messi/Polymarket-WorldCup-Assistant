export type Team = {
  id: string;
  name: string;
  group: string | null;
  aliases: string[];
};

export type Match = {
  id: string;
  stage_id: string;
  home_team_id: string;
  away_team_id: string;
  start_time: string;
  status: "scheduled" | "live" | "final";
  score: string | null;
};

export type NewsItem = {
  id: string;
  source: string;
  published_at: string;
  summary: string;
  related_team_ids: string[];
  related_match_ids: string[];
  related_market_ids: string[];
  impact_tags: string[];
  confidence: number;
};

export type Market = {
  id: string;
  title: string;
  event: string;
  close_time: string;
  volume: number;
  liquidity: number;
  status: string;
  world_cup_tags: string[];
  related_match_ids: string[];
  related_team_ids: string[];
};

export type Opportunity = {
  id: string;
  market_id: string;
  outcome_id: string;
  side: "buy" | "sell";
  signal_types: string[];
  current_price: number;
  reference_range: [number, number];
  edge_score: number;
  liquidity_score: number;
  risk_flags: string[];
  context_tags: string[];
  evidence: string[];
  data_captured_at: string;
};

export type PortfolioSummary = {
  bankroll: number;
  used_capital: number;
  current_value: number;
  max_loss: number;
  position_count: number;
};

export type DashboardPayload = {
  context: {
    teams: Team[];
    matches: Match[];
    stages: unknown[];
    news: NewsItem[];
  };
  markets: Market[];
  snapshots: unknown[];
  opportunities: Opportunity[];
  portfolio: PortfolioSummary;
};

export type RefreshResult = {
  status: string;
  mode: "live" | "seed";
  market_count: number;
  snapshot_count: number;
  news_count: number;
  warnings: string[];
};
