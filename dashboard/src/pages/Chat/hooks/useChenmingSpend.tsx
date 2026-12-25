import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  fetchChenmingPointSpend,
  type ChenmingPointSpend,
  type ChenmingPointSpendChat,
} from "../../../api/modules/chenmingPointSpend";
import type { ChatMessage } from "./sseHelpers";
import { onStreamEvent } from "./chatStore";

const RETRY_MS = 20_000;

export interface ChenmingSpendView {
  chatPoints: ReadonlyMap<string, number>;
  mediaPoints: ReadonlyMap<string, number>;
  total: number | null;
}

const EMPTY_VIEW: ChenmingSpendView = {
  chatPoints: new Map(),
  mediaPoints: new Map(),
  total: null,
};

const ChenmingSpendContext = createContext<ChenmingSpendView>(EMPTY_VIEW);

export function useChenmingSpendValue(): ChenmingSpendView {
  return useContext(ChenmingSpendContext);
}

export function ChenmingSpendProvider({
  value,
  children,
}: {
  value: ChenmingSpendView;
  children: ReactNode;
}) {
  return (
    <ChenmingSpendContext.Provider value={value}>
      {children}
    </ChenmingSpendContext.Provider>
  );
}

function messageSeconds(timestamp: number): number {
  if (timestamp > 1e12) return Math.floor(timestamp / 1000);
  return Math.floor(timestamp);
}

/** 专家的团队会话 id 是 `{房间id}~{专家id}`。回复上常常没有用量字段。 */
export function isTeamMemberThread(
  threadId: string | null | undefined,
  agentId: string | null | undefined,
): boolean {
  const thread = threadId?.trim() ?? "";
  const agent = agentId?.trim() ?? "";
  if (!thread || !agent) return false;
  const suffix = `~${agent}`;
  return thread.endsWith(suffix) && thread.length > suffix.length;
}

/** 用量行对到助手回复。普通对话要求回复自带用量。专家的团队会话只要求有时间。 */
export function assignChatPoints(
  messages: ChatMessage[],
  chats: ChenmingPointSpendChat[],
  options?: { allowWithoutUsage?: boolean },
): Map<string, number> {
  const allowWithoutUsage = options?.allowWithoutUsage === true;
  const candidates = messages.filter(
    (message) =>
      message.role === "assistant" &&
      !message.toolData &&
      message.timestamp > 0 &&
      (allowWithoutUsage || message.usage),
  );
  const used = new Set<string>();
  const assigned = new Map<string, number>();
  for (const row of chats) {
    if (!Number.isInteger(row.points) || row.points <= 0) continue;
    let best: { id: string; dist: number } | null = null;
    for (const message of candidates) {
      if (used.has(message.id)) continue;
      const delta = row.ts - messageSeconds(message.timestamp);
      if (delta < -30 || delta > 1800) continue;
      const dist = Math.abs(delta);
      if (!best || dist < best.dist) best = { id: message.id, dist };
    }
    if (!best) continue;
    used.add(best.id);
    assigned.set(best.id, row.points);
  }
  return assigned;
}

function positiveMedia(spend: ChenmingPointSpend): Map<string, number> {
  const points = new Map<string, number>();
  for (const row of spend.media) {
    if (row.kind !== "image" && row.kind !== "video") continue;
    if (!row.id || !Number.isInteger(row.points) || row.points <= 0) continue;
    points.set(row.id, row.points);
  }
  return points;
}

export function useChenmingSpend(opts: {
  agentId: string | null | undefined;
  threadId: string | null | undefined;
  messages: ChatMessage[];
  isStreaming: boolean;
  historyHydrated: boolean;
}): ChenmingSpendView {
  const { agentId, threadId, messages, isStreaming, historyHydrated } = opts;
  const [spend, setSpend] = useState<ChenmingPointSpend | null>(null);
  const agentRef = useRef(agentId);
  const threadRef = useRef(threadId);
  agentRef.current = agentId;
  threadRef.current = threadId;
  const seqRef = useRef(0);
  const retryTimer = useRef(0);
  const retryUsed = useRef(false);

  const clearRetry = () => {
    if (retryTimer.current) {
      window.clearTimeout(retryTimer.current);
      retryTimer.current = 0;
    }
  };

  const loadRef = useRef<(allowRetry: boolean) => void>(() => {});

  useEffect(() => {
    loadRef.current = (allowRetry: boolean) => {
      const currentAgent = agentRef.current;
      const currentThread = threadRef.current;
      if (!currentAgent || !currentThread) return;
      const seq = ++seqRef.current;
      void fetchChenmingPointSpend({
        agentId: currentAgent,
        threadId: currentThread,
        toolCallIds: [],
      })
        .then((body) => {
          if (seq !== seqRef.current) return;
          if (body.query_failed) {
            if (allowRetry) scheduleRetry();
            return;
          }
          setSpend(body);
          if (body.chats.length > 0 || body.media.length > 0) {
            clearRetry();
            return;
          }
          if (allowRetry) scheduleRetry();
        })
        .catch(() => {
          if (seq !== seqRef.current) return;
          if (allowRetry) scheduleRetry();
        });
    };

    function scheduleRetry() {
      if (retryUsed.current || retryTimer.current) return;
      retryUsed.current = true;
      retryTimer.current = window.setTimeout(() => {
        retryTimer.current = 0;
        loadRef.current(false);
      }, RETRY_MS);
    }
  });

  useEffect(() => {
    setSpend(null);
    retryUsed.current = false;
    clearRetry();
    seqRef.current += 1;
  }, [agentId, threadId]);

  useEffect(() => {
    if (!agentId || !threadId || isStreaming || !historyHydrated) return;
    loadRef.current(true);
  }, [agentId, threadId, isStreaming, historyHydrated]);

  useEffect(() => {
    return onStreamEvent((event) => {
      if (event.kind !== "streamEnd") return;
      if (!agentRef.current || event.sessionId !== threadRef.current) return;
      retryUsed.current = false;
      clearRetry();
      loadRef.current(true);
    });
  }, [agentId, threadId]);

  useEffect(() => clearRetry, []);

  return useMemo(() => {
    if (!spend || spend.query_failed) return EMPTY_VIEW;
    const total =
      Number.isInteger(spend.total) && spend.total > 0 ? spend.total : null;
    return {
      chatPoints: assignChatPoints(messages, spend.chats, {
        allowWithoutUsage: isTeamMemberThread(threadId, agentId),
      }),
      mediaPoints: positiveMedia(spend),
      total,
    };
  }, [agentId, messages, spend, threadId]);
}
