import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import cx from "classnames";
import { request } from "../../../api/request";
import { useCurrentUser } from "../../../hooks/useCurrentUser";
import { OctopEmptyMascot } from "../../../components/EmptyState";
import { ExpertCard, type ExpertSummary } from "./ExpertCard";
import styles from "../index.module.less";

interface TeacherBuddyExpertList {
  configured: boolean;
  experts: ExpertSummary[];
}

export const TEACHERBUDDY_SOURCE = "teacherbuddy";
export const TEACHERBUDDY_SHARE_SOURCE = "teacherbuddy-share";

const TEACHERBUDDY_PANELS = {
  [TEACHERBUDDY_SOURCE]: {
    endpoint: "/teacherbuddy-experts",
    emptyKey: "experts.teacherbuddyEmpty",
    missingKey: "experts.teacherbuddyMissing",
    labelKey: "experts.teacherbuddyScene",
  },
  [TEACHERBUDDY_SHARE_SOURCE]: {
    endpoint: "/teacherbuddy-shared-experts",
    emptyKey: "experts.teacherbuddyShareEmpty",
    missingKey: "experts.teacherbuddyShareMissing",
    labelKey: "experts.teacherbuddyShareScene",
  },
} as const;

export function isTeacherBuddySource(
  source: string,
): source is keyof typeof TEACHERBUDDY_PANELS {
  return source in TEACHERBUDDY_PANELS;
}

export function TeacherBuddySourceTabs({
  source,
  onSelect,
}: {
  source: string;
  onSelect: (source: keyof typeof TEACHERBUDDY_PANELS) => void;
}) {
  const showTemplates = useCurrentUser()?.role === "admin";
  useEffect(() => {
    if (!showTemplates && source === TEACHERBUDDY_SOURCE) {
      onSelect(TEACHERBUDDY_SHARE_SOURCE);
    }
  }, [onSelect, showTemplates, source]);
  const keys = (
    Object.keys(TEACHERBUDDY_PANELS) as (keyof typeof TEACHERBUDDY_PANELS)[]
  ).filter((key) => showTemplates || key !== TEACHERBUDDY_SOURCE);
  return (
    <>
      {keys.map((key) => (
        <TeacherBuddySourceButton
          key={key}
          labelKey={TEACHERBUDDY_PANELS[key].labelKey}
          selected={source === key}
          onSelect={() => onSelect(key)}
        />
      ))}
    </>
  );
}

export function TeacherBuddySourceButton({
  labelKey,
  selected,
  onSelect,
}: {
  labelKey: string;
  selected: boolean;
  onSelect: () => void;
}) {
  const { t } = useTranslation();
  return (
    <button
      type="button"
      role="tab"
      aria-selected={selected}
      className={cx(
        styles.marketSourceTab,
        selected && styles.marketSourceTabActive,
      )}
      onClick={onSelect}
    >
      {t(labelKey)}
    </button>
  );
}

export default function TeacherBuddyExpertPanel({
  source,
  lang,
  installedExpertIds,
  onCreate,
}: {
  source: keyof typeof TEACHERBUDDY_PANELS;
  lang: "zh" | "en";
  installedExpertIds: Set<string>;
  onCreate: (expert: ExpertSummary) => void;
}) {
  const panel = TEACHERBUDDY_PANELS[source];
  const { t } = useTranslation();
  const showTemplates = useCurrentUser()?.role === "admin";
  const hidden = source === TEACHERBUDDY_SOURCE && !showTemplates;
  const [loading, setLoading] = useState(true);
  const [configured, setConfigured] = useState(false);
  const [experts, setExperts] = useState<ExpertSummary[]>([]);

  useEffect(() => {
    if (hidden) return;
    let cancelled = false;
    request<TeacherBuddyExpertList>(panel.endpoint)
      .then((data) => {
        if (cancelled) return;
        setConfigured(data.configured);
        setExperts(data.experts ?? []);
      })
      .catch(() => {
        if (!cancelled) {
          setConfigured(false);
          setExperts([]);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [hidden, panel.endpoint]);

  if (hidden || loading) {
    return null;
  }
  if (!configured || experts.length === 0) {
    return (
      <div className={styles.emptyLayout}>
        <OctopEmptyMascot />
        <p>
          {configured ? t(panel.emptyKey) : t(panel.missingKey)}
        </p>
      </div>
    );
  }
  return (
    <div className={styles.cardGrid}>
      {experts.map((expert) => (
        <ExpertCard
          key={expert.id}
          expert={expert}
          lang={lang}
          isInstalled={installedExpertIds.has(expert.id)}
          onCreate={onCreate}
        />
      ))}
    </div>
  );
}
