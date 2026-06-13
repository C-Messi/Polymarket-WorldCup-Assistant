# Polymarket World Cup Assistant

Local paper-mode assistant for reviewing World Cup-related Polymarket opportunities, portfolio risk, and tournament context.

## Structure

- `service/` - FastAPI backend with seed data, signal engine, paper portfolio, and risk checks.
- `web/` - React/Vite frontend with the three-column dashboard.
- `docs/plan/` - initial product notes.
- `docs/superpowers/specs/` - approved design specs.
- `docs/superpowers/plans/` - implementation plans.

## Backend

```bash
cd service
uv run pytest
uv run uvicorn app.main:app --reload --port 8000
```

`POST /api/refresh` attempts to replace seed market data with live public Polymarket data and lightweight public news context. If external data is unavailable or malformed, the service keeps the current repository contents and returns degraded seed mode metadata instead of clearing the dashboard.

## Frontend

```bash
cd web
npm install
npm test
npm run build
npm run dev
```

The frontend dev server proxies `/api` to `http://127.0.0.1:8000`.
