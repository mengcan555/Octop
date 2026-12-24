import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { message } from "@/utils/antdMessage";
import { showConfirmModal } from "@/utils/confirmModal";
import { request } from "../../api/request";
import { OctopCardChip } from "../../components/OctopCard";

interface TeacherBuddySkillUpdate {
  package_id: string;
  skill_id: string;
  installed_version: string;
  share_version: string;
}

let loaded: Promise<TeacherBuddySkillUpdate[]> | null = null;

function loadUpdates(force = false): Promise<TeacherBuddySkillUpdate[]> {
  if (!loaded || force) {
    loaded = request<{ updates: TeacherBuddySkillUpdate[] }>(
      "/teacherbuddy-skill-updates",
    )
      .then((data) => data.updates ?? [])
      .catch(() => []);
  }
  return loaded;
}

export function TeacherBuddySkillUpdateButton({
  packageId,
  skillId,
  onUpdated,
}: {
  packageId: string;
  skillId: string;
  onUpdated?: () => Promise<void> | void;
}) {
  const { t } = useTranslation();
  const [update, setUpdate] = useState<TeacherBuddySkillUpdate | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let cancelled = false;
    loadUpdates().then((updates) => {
      if (cancelled) return;
      setUpdate(
        updates.find(
          (item) => item.package_id === packageId && item.skill_id === skillId,
        ) ?? null,
      );
    });
    return () => {
      cancelled = true;
    };
  }, [packageId, skillId]);

  if (!update) return null;

  const apply = () => {
    setBusy(true);
    request(`/teacherbuddy-skill-updates/${packageId}/${encodeURIComponent(skillId)}`, {
      method: "POST",
    })
      .then(async () => {
        message.success(t("skillPackages.shareUpdateDone"));
        setUpdate(null);
        loaded = null;
        await onUpdated?.();
      })
      .catch(() => {
        message.error(t("skillPackages.shareUpdateFailed"));
      })
      .finally(() => setBusy(false));
  };

  return (
    <OctopCardChip
      disabled={busy}
      onClick={(event) => {
        event.stopPropagation();
        showConfirmModal({
          title: t("skillPackages.shareUpdate"),
          content: t("skillPackages.shareUpdateConfirm", {
            version: update.share_version,
          }),
          okText: t("skillPackages.shareUpdate"),
          cancelText: t("common.cancel"),
          onOk: apply,
        });
      }}
    >
      {t("skillPackages.shareUpdate")}
    </OctopCardChip>
  );
}
