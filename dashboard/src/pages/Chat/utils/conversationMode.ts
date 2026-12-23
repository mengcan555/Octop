export type ConversationMode = "ask" | "plan" | "craft";

export const DEFAULT_CONVERSATION_MODE: ConversationMode = "craft";

/** Display order for mode pickers / selects; labels come from chat.conversationMode.*. */
export const CONVERSATION_MODES: readonly ConversationMode[] = [
  "craft",
  "plan",
  "ask",
];

export function parseConversationMode(value: unknown): ConversationMode {
  if (value === "ask" || value === "plan" || value === "craft") return value;
  return DEFAULT_CONVERSATION_MODE;
}

// 2026-12-23 10:40 只认接口给出的固定模式，没有则表示用户还能自己选
export function fixedConversationMode(value: unknown): ConversationMode | null {
  if (value === "ask" || value === "plan" || value === "craft") return value;
  return null;
}

export function isRestrictedConversationMode(mode: ConversationMode): boolean {
  return mode === "ask" || mode === "plan";
}
