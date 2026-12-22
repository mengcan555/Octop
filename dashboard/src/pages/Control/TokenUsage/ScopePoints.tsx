import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { useTranslation } from "react-i18next";
import {
  fetchUsagePoints,
  type UsagePointsPage,
  type UsagePointsResponse,
} from "../../../api/modules/chenmingUsagePoints";
import type { UsageQueryScope } from "../../../api/modules/usage";
import { formatCompactCount, formatExactCount } from "./formatUsageCount";
import styles from "./index.module.less";

interface UsagePointsState {
  loading: boolean;
  queryFailed: boolean;
  total: number | null;
  image: number;
  video: number;
  points: Record<string, number>;
  sessions: Record<string, number>;
}

const EMPTY: UsagePointsState = {
  loading: true,
  queryFailed: false,
  total: null,
  image: 0,
  video: 0,
  points: {},
  sessions: {},
};

const UsagePointsContext = createContext<UsagePointsState>(EMPTY);

export function UsagePointsProvider({
  scope,
  page,
  children,
}: {
  scope: UsageQueryScope;
  page: UsagePointsPage;
  children: ReactNode;
}) {
  const [state, setState] = useState<UsagePointsState>(EMPTY);

  useEffect(() => {
    let alive = true;
    setState((prev) => ({ ...prev, loading: true, queryFailed: false }));
    fetchUsagePoints(scope, page)
      .then((res) => {
        if (!alive) return;
        setState(toState(res));
      })
      .catch(() => {
        if (!alive) return;
        setState({ ...EMPTY, loading: false, queryFailed: true });
      });
    return () => {
      alive = false;
    };
  }, [scope, page.limit, page.offset, page.query]);

  return (
    <UsagePointsContext.Provider value={state}>
      {children}
    </UsagePointsContext.Provider>
  );
}

export function UsagePointsHairline() {
  const view = usePointsView();
  return (
    <div className={styles.hairlineKpiCell} title={view.title}>
      <div className={styles.kpiLabel}>{view.label}</div>
      <div className={styles.kpiValueCompact}>{view.value}</div>
      <div className={styles.kpiSub}>{view.sub}</div>
    </div>
  );
}

export function UsagePointsHero() {
  const view = usePointsView();
  return (
    <div className={styles.heroCard} title={view.title}>
      <div className={styles.heroCardHead}>
        <span className={styles.kpiLabel}>{view.label}</span>
      </div>
      <div className={styles.kpiValueHero}>{view.value}</div>
      <div className={styles.kpiSub}>{view.sub}</div>
    </div>
  );
}

function usePointsView() {
  const { t, i18n } = useTranslation();
  const state = useContext(UsagePointsContext);
  const locale = i18n.language || "zh";
  const withMedia = state.image > 0 || state.video > 0;
  let value = "…";
  let sub = "";
  if (!state.loading && state.queryFailed) {
    value = t("tokenUsage.pointsFailed");
  } else if (!state.loading && state.total != null) {
    value = formatCompactCount(state.total, locale);
    sub = withMedia
      ? t("tokenUsage.pointsMediaSub", {
          image: formatExactCount(state.image, locale),
          video: formatExactCount(state.video, locale),
        })
      : "";
  }
  return {
    label: t("tokenUsage.pointsGrand"),
    value,
    sub,
    title:
      state.total != null
        ? formatExactCount(state.total, locale)
        : t("tokenUsage.pointsHint"),
  };
}

export function SessionPointsCell({ threadId }: { threadId: string }) {
  const points = useSessionPoint(threadId);
  if (points == null) return null;
  return <>{points}</>;
}

export function useSessionPoint(threadId: string): number | null {
  const value = useContext(UsagePointsContext).sessions[threadId];
  return typeof value === "number" && value > 0 ? value : null;
}

export function useUsagePoint(id: number): number | null {
  const points = useContext(UsagePointsContext).points;
  const value = points[String(id)];
  return typeof value === "number" ? value : null;
}

function toState(res: UsagePointsResponse): UsagePointsState {
  if (res.query_failed) {
    return { ...EMPTY, loading: false, queryFailed: true };
  }
  return {
    loading: false,
    queryFailed: false,
    total: res.total,
    image: res.image ?? 0,
    video: res.video ?? 0,
    points: res.points ?? {},
    sessions: res.sessions ?? {},
  };
}
