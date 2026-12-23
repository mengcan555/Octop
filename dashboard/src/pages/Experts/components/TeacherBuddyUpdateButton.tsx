import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";
import { message } from "@/utils/antdMessage";
import { showConfirmModal } from "@/utils/confirmModal";
import { request } from "../../../api/request";
import styles from "../index.module.less";

interface TeacherBuddyUpdate {
  agent_id: string;
  installed_version: string;
  share_version: string;
}

let loaded: Promise<TeacherBuddyUpdate[]> | null = null;

function loadUpdates(force = false): Promise<TeacherBuddyUpdate[]> {
  if (!loaded || force) {
    loaded = request<{ updates: TeacherBuddyUpdate[] }>("/teacherbuddy-expert-updates")
      .then((data) => data.updates ?? [])
      .catch(() => []);
  }
  return loaded;
}

export function TeacherBuddyUpdateButton({
  agentId,
  templateName,
}: {
  agentId: string;
  templateName?: string | null;
}) {
  const { t } = useTranslation();
  const [update, setUpdate] = useState<TeacherBuddyUpdate | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!templateName) return;
    let cancelled = false;
    loadUpdates().then((updates) => {
      if (cancelled) return;
      setUpdate(updates.find((item) => item.agent_id === agentId) ?? null);
    });
    return () => {
      cancelled = true;
    };
  }, [agentId, templateName]);

  if (!update) return null;

  const apply = () => {
    setBusy(true);
    request(`/teacherbuddy-expert-updates/${agentId}`, { method: "POST" })
      .then(() => {
        message.success(t("experts.templateUpdateDone"));
        setUpdate(null);
        loaded = null;
      })
      .catch(() => {
        message.error(t("experts.templateUpdateFailed"));
      })
      .finally(() => setBusy(false));
  };

  return (
    <button
      type="button"
      className={styles.agentCard2Chip}
      disabled={busy}
      onClick={() =>
        showConfirmModal({
          title: t("experts.templateUpdate"),
          content: t("experts.templateUpdateConfirm", {
            version: update.share_version,
          }),
          okText: t("experts.templateUpdate"),
          cancelText: t("common.cancel"),
          onOk: apply,
        })
      }
    >
      {t("experts.templateUpdate")}
    </button>
  );
}
