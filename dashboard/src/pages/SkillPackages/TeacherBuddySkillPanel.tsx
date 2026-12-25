import { useEffect, useState } from "react";
import { Empty, Spin } from "antd";
import type { TabsProps } from "antd";
import { DownloadCloud } from "lucide-react";
import { useTranslation } from "react-i18next";

import {
  teacherbuddySkillsApi,
  type TeacherBuddySkill,
} from "../../api/modules/teacherbuddySkills";
import type { SkillPackageDetail } from "../../api/types/skillPackage";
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
} from "../../components/OctopCard";
import TabLabel from "../../components/TabLabel";
import { useCurrentUser } from "../../hooks/useCurrentUser";
import { showApiError } from "../../utils/showApiToast";
import skillStyles from "../Agent/Skills/index.module.less";

export const TEACHERBUDDY_SKILL_SHARE = "teacherbuddy-skill-share";
export const TEACHERBUDDY_SKILL_TEMPLATE = "teacherbuddy-skill";

export type SkillPageTab =
  | "my"
  | "market"
  | typeof TEACHERBUDDY_SKILL_SHARE
  | typeof TEACHERBUDDY_SKILL_TEMPLATE;

// 2026-12-25 模板页签排在共享页签前面，页签顺序跟这里的键顺序走。
const PANELS = {
  [TEACHERBUDDY_SKILL_TEMPLATE]: {
    labelKey: "skillPackages.teacherbuddyTab",
    emptyKey: "skillPackages.teacherbuddyEmpty",
    missingKey: "skillPackages.teacherbuddyMissing",
  },
  [TEACHERBUDDY_SKILL_SHARE]: {
    labelKey: "skillPackages.teacherbuddyShareTab",
    emptyKey: "skillPackages.teacherbuddyShareEmpty",
    missingKey: "skillPackages.teacherbuddyShareMissing",
  },
} as const;

export function useKeepVisibleSkillTab(
  pageTab: string,
  setPageTab: (tab: SkillPageTab) => void,
) {
  const showTemplates = useCurrentUser()?.role === "admin";
  useEffect(() => {
    if (!showTemplates && pageTab === TEACHERBUDDY_SKILL_TEMPLATE) {
      setPageTab(TEACHERBUDDY_SKILL_SHARE);
    }
  }, [pageTab, setPageTab, showTemplates]);
}

function TeacherBuddySkillPanel({
  source,
  onCreated,
}: {
  source: keyof typeof PANELS;
  onCreated: (pkg: SkillPackageDetail) => Promise<void>;
}) {
  const panel = PANELS[source];
  const { t } = useTranslation();
  const showTemplates = useCurrentUser()?.role === "admin";
  const hidden = source === TEACHERBUDDY_SKILL_TEMPLATE && !showTemplates;
  const [loading, setLoading] = useState(true);
  const [configured, setConfigured] = useState(false);
  const [skills, setSkills] = useState<TeacherBuddySkill[]>([]);
  const [addingId, setAddingId] = useState<string | null>(null);

  useEffect(() => {
    if (hidden) return;
    let cancelled = false;
    const load =
      source === TEACHERBUDDY_SKILL_TEMPLATE
        ? teacherbuddySkillsApi.listTemplates
        : teacherbuddySkillsApi.listShare;
    load()
      .then((data) => {
        if (cancelled) return;
        setConfigured(data.configured);
        setSkills(data.skills ?? []);
      })
      .catch((error) => {
        if (cancelled) return;
        setConfigured(false);
        setSkills([]);
        showApiError(error, t("skillPackages.loadFailed"), t);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [hidden, source, t]);

  const addSkill = async (skill: TeacherBuddySkill) => {
    if (addingId) return;
    setAddingId(skill.id);
    try {
      const pkg =
        source === TEACHERBUDDY_SKILL_TEMPLATE
          ? await teacherbuddySkillsApi.addTemplate(skill.id)
          : await teacherbuddySkillsApi.addShare(skill.id);
      await onCreated(pkg);
    } catch (error) {
      showApiError(error, t("skillPackages.importFailed"), t);
    } finally {
      setAddingId(null);
    }
  };

  if (hidden || loading) {
    return (
      <div style={{ display: "grid", placeItems: "center", minHeight: 240 }}>
        {hidden ? null : <Spin />}
      </div>
    );
  }
  if (!configured || skills.length === 0) {
    return (
      <Empty
        description={t(configured ? panel.emptyKey : panel.missingKey)}
      />
    );
  }
  return (
    <div>
      <div className={skillStyles.gridToolbar}>
        <span className={skillStyles.gridCount}>
          {t("skillPackages.teacherbuddyTotal", { count: skills.length })}
        </span>
      </div>
      <OctopCardGrid>
        {skills.map((skill) => (
          <OctopCard key={skill.id}>
            <OctopCardHeader>
              <OctopCardTitleBlock>
                <OctopCardNameRow>
                  <OctopCardName>{skill.name || skill.id}</OctopCardName>
                  {skill.version ? (
                    <OctopCardFlag>{skill.version}</OctopCardFlag>
                  ) : null}
                </OctopCardNameRow>
                <OctopCardId
                  value={skill.id}
                  label={t("skills.idLabel")}
                  copyTitle={t("skills.copyId")}
                />
              </OctopCardTitleBlock>
            </OctopCardHeader>
            <OctopCardDesc title={skill.description || undefined}>
              {skill.description || t("skillPackages.noDescription")}
            </OctopCardDesc>
            <OctopCardFooter>
              <OctopCardFooterStart />
              <OctopCardFooterRight>
                <OctopCardOutlineBtn
                  disabled={Boolean(addingId)}
                  onClick={() => void addSkill(skill)}
                >
                  <DownloadCloud size={13} />
                  {addingId === skill.id
                    ? t("common.loading")
                    : t("skillPackages.addAsPackage")}
                </OctopCardOutlineBtn>
              </OctopCardFooterRight>
            </OctopCardFooter>
          </OctopCard>
        ))}
      </OctopCardGrid>
    </div>
  );
}

export function useTeacherBuddySkillTabs(
  onCreated: (pkg: SkillPackageDetail) => Promise<void>,
): NonNullable<TabsProps["items"]> {
  const { t } = useTranslation();
  const showTemplates = useCurrentUser()?.role === "admin";
  const keys = (
    Object.keys(PANELS) as (keyof typeof PANELS)[]
  ).filter((key) => showTemplates || key !== TEACHERBUDDY_SKILL_TEMPLATE);
  return keys.map((key) => ({
    key,
    label: <TabLabel>{t(PANELS[key].labelKey)}</TabLabel>,
    children: <TeacherBuddySkillPanel source={key} onCreated={onCreated} />,
  }));
}
