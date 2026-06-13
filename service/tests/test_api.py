from fastapi.testclient import TestClient

from app.main import app


def test_health_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_dashboard_returns_three_column_payload() -> None:
    client = TestClient(app)

    response = client.get("/api/dashboard")

    assert response.status_code == 200
    payload = response.json()
    assert payload["context"]["matches"]
    assert payload["opportunities"]
    assert payload["portfolio"]["bankroll"] == 1000


def test_paper_order_endpoint_executes_simulated_order() -> None:
    client = TestClient(app)
    opportunity_id = client.get("/api/dashboard").json()["opportunities"][0]["id"]

    response = client.post(
        "/api/paper-orders",
        json={"opportunity_id": opportunity_id, "size": 5, "max_snapshot_age_minutes": 10000000},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "executed"


def test_refresh_returns_structured_live_refresh_metadata() -> None:
    client = TestClient(app)

    response = client.post("/api/refresh")

    assert response.status_code == 200
    payload = response.json()
    assert set(payload) >= {"status", "mode", "market_count", "snapshot_count", "news_count", "warnings"}
    assert payload["mode"] in {"live", "seed"}
    assert isinstance(payload["warnings"], list)
