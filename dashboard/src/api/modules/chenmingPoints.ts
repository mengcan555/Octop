import { request } from "../request";

export interface ChenmingPointQuery {
  configured: boolean;
  allow: boolean;
  remain_count: number | null;
  message: string | null;
  query_failed: boolean;
}

/** 只有 quota.canContinue 且剩余积分大于 0 才允许发送。 */
export async function chenmingPointsAllowSend(): Promise<{ allow: boolean }> {
  try {
    const body = await request<ChenmingPointQuery>("/chenming/point-query", {
      method: "POST",
    });
    const remain = body.remain_count;
    if (body.allow === true && typeof remain === "number" && remain > 0) {
      return { allow: true };
    }
  } catch {
    /* 查不到积分时按不足处理 */
  }
  return { allow: false };
}
