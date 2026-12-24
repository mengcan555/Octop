import { useEffect, useState } from "react";
import { Empty, Spin } from "antd";
import { DownloadCloud } from "lucide-react";
import { useTranslation } from "react-i18next";
import cx from "classnames";

import {
  teacherbuddyTeamsApi,
  type TeacherBuddyTeam,
} from "../../../api/modules/teacherbuddyTeams";
import {
  OctopCard,
  OctopCardDesc,
  OctopCardFlag,
  OctopCardFooter,
  OctopCardFooterRight,
  OctopCardFooterStart,
  OctopCardGrid,
  OctopCardHeader,
  OctopCardId,
  OctopCardName,
  OctopCardNameRow,
  OctopCardOutlineBtn,
  OctopCardTitleBlock,
} from "../../../components/OctopCard";
import { useCurrentUser } from "../../../hooks/useCurrentUser";
import { pickLocale } from "../../../utils/localizedText";
import { showApiError } from "../../../utils/showApiToast";
import styles from "../index.module.less";

export const TEACHERBUDDY_TEAM_SHARE = "share";
export const TEACHERBUDDY_TEAM_TEMPLATE = "template";

const PANELS = {
  [TEACHERBUDDY_TEAM_SHARE]: {
    labelKey: "experts.teacherbuddyTeamShare",
    emptyKey: "experts.teacherbuddyTeamShareEmpty",
    missingKey: "experts.teacherbuddyTeamShareMissing",
  },
  [TEACHERBUDDY_TEAM_TEMPLATE]: {
    labelKey: "experts.teacherbuddyTeamTemplate",
    emptyKey: "experts.teacherbuddyTeamEmpty",
    missingKey: "experts.teacherbuddyTeamMissing",
  },
} as const;

export function TeacherBuddyTeamSourceTabs({
  source,
  onSelect,
}: {
  source: keyof typeof PANELS;
  onSelect: (source: keyof typeof PANELS) => void;
}) {
  const { t } = useTranslation();
  const showTemplates = useCurrentUser()?.role === "admin";
  useEffect(() => {
    if (!showTemplates && source === TEACHERBUDDY_TEAM_TEMPLATE) {
      onSelect(TEACHERBUDDY_TEAM_SHARE);
    }
  }, [onSelect, showTemplates, source]);
  const keys = (
    Object.keys(PANELS) as (keyof typeof PANELS)[]
  ).filter((key) => showTemplates || key !== TEACHERBUDDY_TEAM_TEMPLATE);
  return (
    <div className={styles.marketSourceTabs}>
      {keys.map((key) => (
        <button
          key={key}
          type="button"
          role="tab"
          aria-selected={source === key}
          className={cx(
            styles.marketSourceTab,
            source === key && styles.marketSourceTabActive,
          )}
          onClick={() => onSelect(key)}
        >
          {t(PANELS[key].labelKey)}
        </button>
      ))}
    </div>
  );
}

export default function TeacherBuddyTeamPanel({
  onCreated,
}: {
  onCreated: () => void;
}) {
  const { t, i18n } = useTranslation();
  const lang = i18n.language.startsWith("zh") ? "zh" : "en";
  const showTemplates = useCurrentUser()?.role === "admin";
  const [source, setSource] = useState<keyof typeof PANELS>(
    TEACHERBUDDY_TEAM_SHARE,
  );
  const hidden = source === TEACHERBUDDY_TEAM_TEMPLATE && !showTemplates;
  const panel = PANELS[source];
  const [loading, setLoading] = useState(true);
  const [configured, setConfigured] = useState(false);
  const [teams, setTeams] = useState<TeacherBuddyTeam[]>([]);
  const [creatingId, setCreatingId] = useState<string | null>(null);

  useEffect(() => {
    if (hidden) return;
    let cancelled = false;
    setLoading(true);
    const load =
      source === TEACHERBUDDY_TEAM_TEMPLATE
        ? teacherbuddyTeamsApi.listTemplates
        : teacherbuddyTeamsApi.listShare;
    load()
      .then((data) => {
        if (cancelled) return;
        setConfigured(Boolean(data.configured));
        setTeams(data.teams ?? []);
      })
      .catch(() => {
        if (!cancelled) {
          setConfigured(false);
          setTeams([]);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [hidden, source]);

  const createTeam = async (team: TeacherBuddyTeam) => {
    if (source !== TEACHERBUDDY_TEAM_SHARE || creatingId) return;
    setCreatingId(team.id);
    try {
      await teacherbuddyTeamsApi.createFromShare(team.id);
      onCreated();
    } catch (error) {
      showApiError(error, t("experts.createFailed"), t);
    } finally {
      setCreatingId(null);
    }
  };

  return (
    <div>
      <TeacherBuddyTeamSourceTabs source={source} onSelect={setSource} />
      {hidden || loading ? (
        <div style={{ display: "grid", placeItems: "center", minHeight: 240 }}>
          {hidden ? null : <Spin />}
        </div>
      ) : !configured || teams.length === 0 ? (
        <Empty description={t(configured ? panel.emptyKey : panel.missingKey)} />
      ) : (
        <OctopCardGrid>
          {teams.map((team) => {
            const name = pickLocale(team.label, lang) || team.id;
            const description = pickLocale(team.description, lang);
            return (
              <OctopCard key={team.id}>
                <OctopCardHeader>
                  <OctopCardTitleBlock>
                    <OctopCardNameRow>
                      <OctopCardName>{name}</OctopCardName>
                      {team.version ? (
                        <OctopCardFlag>{team.version}</OctopCardFlag>
                      ) : null}
                    </OctopCardNameRow>
                    <OctopCardId
                      value={team.id}
                      label={t("experts.teamId")}
                      copyTitle={t("experts.copyTeamId")}
                    />
                  </OctopCardTitleBlock>
                </OctopCardHeader>
                <OctopCardDesc title={description || undefined}>
                  {description || t("experts.teacherbuddyTeamNoDescription")}
                </OctopCardDesc>
                {source === TEACHERBUDDY_TEAM_SHARE ? (
                  <OctopCardFooter>
                    <OctopCardFooterStart />
                    <OctopCardFooterRight>
                      <OctopCardOutlineBtn
                        disabled={Boolean(creatingId)}
                        onClick={() => void createTeam(team)}
                      >
                        <DownloadCloud size={13} />
                        {creatingId === team.id
                          ? t("common.loading")
                          : t("experts.teams.create")}
                      </OctopCardOutlineBtn>
                    </OctopCardFooterRight>
                  </OctopCardFooter>
                ) : null}
              </OctopCard>
            );
          })}
        </OctopCardGrid>
      )}
    </div>
  );
}
