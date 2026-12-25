import { describe, expect, it } from "vitest";
import {
  assignChatPoints,
  isTeamMemberThread,
} from "./useChenmingSpend";
import type { ChatMessage } from "./sseHelpers";

function reply(id: string, timestamp: number, usage?: ChatMessage["usage"]): ChatMessage {
  return {
    id,
    role: "assistant",
    content: "done",
    timestamp,
    usage,
  } as ChatMessage;
}

describe("team member point display", () => {
  it("matches a reply that has no usage row on the member thread", () => {
    expect(isTeamMemberThread("room1~expertA", "expertA")).toBe(true);
    expect(isTeamMemberThread("room1", "expertA")).toBe(false);
    const points = assignChatPoints(
      [reply("m1", 1_700_000_000_000)],
      [{ id: 7, ts: 1_700_000_010, points: 4 }],
      { allowWithoutUsage: true },
    );
    expect(points.get("m1")).toBe(4);
  });

  it("leaves a normal reply without usage unmatched", () => {
    const points = assignChatPoints(
      [reply("m1", 1_700_000_000_000)],
      [{ id: 7, ts: 1_700_000_010, points: 4 }],
    );
    expect(points.size).toBe(0);
  });
});
