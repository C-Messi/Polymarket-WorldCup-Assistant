import type { DashboardPayload } from "../api/types";

type Props = {
  context: DashboardPayload["context"];
};

export function WorldCupContextPanel({ context }: Props) {
  return (
    <section className="panel context-panel">
      <div className="panel-header">
        <h1>World Cup</h1>
        <span>{context.matches.length} matches</span>
      </div>
      <div className="stack">
        {context.matches.map((match) => (
          <article className="row-card" key={match.id}>
            <strong>
              {match.home_team_id.toUpperCase()} vs {match.away_team_id.toUpperCase()}
            </strong>
            <span>
              {match.status} · {match.start_time}
            </span>
          </article>
        ))}
      </div>
      <div className="news-list">
        {context.news.map((item) => (
          <p key={item.id}>{item.summary}</p>
        ))}
      </div>
    </section>
  );
}
