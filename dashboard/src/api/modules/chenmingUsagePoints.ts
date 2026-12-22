import { request } from "../request";
import type { UsageQueryScope } from "./usage";

export interface UsagePointsPage {
  limit: number;
  offset: number;
  query?: string;
}

export interface UsagePointsResponse {
  total: number;
  image: number;
  video: number;
  query_failed: boolean;
  points: Record<string, number>;
  sessions: Record<string, number>;
}

export function fetchUsagePoints(
  scope: UsageQueryScope,
  page: UsagePointsPage,
): Promise<UsagePointsResponse> {
  const qs = new URLSearchParams({ window: scope.window });
  if (scope.isAdmin && scope.userId != null) {
    qs.set("user_id", String(scope.userId));
  }
  if (scope.agentId) {
    qs.set("agent_id", scope.agentId);
  }
  if (scope.source && scope.source !== "all") {
    qs.set("source", scope.source);
  }
  if (scope.model && scope.model !== "all") {
    qs.set("model", scope.model);
  }
  qs.set("limit", String(page.limit));
  qs.set("offset", String(page.offset));
  if (page.query) {
    qs.set("q", page.query);
  }
  return request<UsagePointsResponse>(`/chenming/usage-points?${qs.toString()}`);
}
