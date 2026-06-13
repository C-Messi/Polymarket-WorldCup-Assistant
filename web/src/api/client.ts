import type { DashboardPayload, RefreshResult } from "./types";

export async function refreshLiveData(): Promise<RefreshResult> {
  const response = await fetch("/api/refresh", { method: "POST" });
  if (!response.ok) {
    throw new Error(`Refresh request failed: ${response.status}`);
  }
  return response.json() as Promise<RefreshResult>;
}

export async function fetchDashboard(): Promise<DashboardPayload> {
  const response = await fetch("/api/dashboard");
  if (!response.ok) {
    throw new Error(`Dashboard request failed: ${response.status}`);
  }
  return response.json() as Promise<DashboardPayload>;
}

export async function executePaperOrder(opportunityId: string, size: number) {
  const response = await fetch("/api/paper-orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      opportunity_id: opportunityId,
      size,
      max_snapshot_age_minutes: 10000000
    })
  });
  if (!response.ok) {
    const payload = (await response.json()) as { detail?: string };
    throw new Error(payload.detail ?? `Paper order failed: ${response.status}`);
  }
  return response.json();
}
