import { request } from "../request";

export interface ChenmingPointQuery {
  configured: boolean;
  allow: boolean;
  remain_count: number | null;
  message: string | null;
  query_failed: boolean;
}

/** 没有权益直接拒绝。有权益时，积分可继续且余额大于 0 才允许发送。 */
export async function chenmingPointsAllowSend(): Promise<{
  allow: boolean;
  message: string | null;
}> {
  try {
    const body = await request<ChenmingPointQuery>("/chenming/point-query", {
      method: "POST",
    });
    const remain = body.remain_count;
    if (body.allow === true && typeof remain === "number" && remain > 0) {
      return { allow: true, message: null };
    }
    return { allow: false, message: body.message };
  } catch {
    /* 查不到积分时按不足处理 */
  }
  return { allow: false, message: null };
}
