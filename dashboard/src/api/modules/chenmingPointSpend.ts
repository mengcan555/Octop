import { request } from "../request";

export interface ChenmingPointSpendChat {
  id: number;
  ts: number;
  points: number;
}

export interface ChenmingPointSpendMedia {
  id: string;
  kind: string;
  points: number;
}

export interface ChenmingPointSpend {
  chats: ChenmingPointSpendChat[];
  media: ChenmingPointSpendMedia[];
  total: number;
  query_failed: boolean;
}

/** 回读当前对话已经扣掉的积分。不扣分。 */
export function fetchChenmingPointSpend(body: {
  agentId: string;
  threadId: string;
  toolCallIds: string[];
}): Promise<ChenmingPointSpend> {
  return request<ChenmingPointSpend>("/chenming/point-spend", {
    method: "POST",
    body: JSON.stringify(body),
  });
}
