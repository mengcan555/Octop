import { Dropdown, Tooltip } from "antd";
import type { MenuProps } from "antd";
import {
  BotMessageSquare,
  BrainCircuit,
  Ellipsis,
  NotebookPen,
  Blocks,
  Circle,
  Route,
  Hammer,
} from "lucide-react";
import { useTranslation } from "react-i18next";

interface AgentMoreActionsProps {
  buttonClassName: string;
  onSkills: () => void;
  onSubagents: () => void;
  onTools: () => void;
  onPlugins: () => void;
  onMbti: () => void;
  onMemory: () => void;
  onChannels: () => void;
  /** Managed experts omit MBTI. Tools and plugins stay. */
  managed?: boolean;
  /** Extra entries rendered at the top of the menu (edit / delete / …). */
  extraItems?: MenuProps["items"];
}

/** Overflow menu for expert catalog actions (skills / subagents / …). */
export default function AgentMoreActions({
  buttonClassName,
  onSkills,
  onSubagents,
  onTools,
  onPlugins,
  onMbti,
  onMemory,
  onChannels,
  managed = false,
  extraItems,
}: AgentMoreActionsProps) {
  const { t } = useTranslation();

  const items: MenuProps["items"] = [
    ...(extraItems && extraItems.length > 0
      ? [...extraItems, { type: "divider" as const }]
      : []),
    {
      key: "skills",
      icon: <Circle size={14} />,
      label: t("experts.skillsBtn"),
      onClick: onSkills,
    },
    {
      key: "subagents",
      icon: <BotMessageSquare size={14} />,
      label: t("experts.subagentsBtn"),
      onClick: onSubagents,
    },
    {
      key: "tools",
      icon: <Hammer size={14} />,
      label: t("experts.toolsBtn"),
      onClick: onTools,
    },
    {
      key: "plugins",
      icon: <Blocks size={14} />,
      label: t("experts.pluginsBtn"),
      onClick: onPlugins,
    },
    ...(managed
      ? []
      : [
          {
            key: "mbti",
            icon: <BrainCircuit size={14} />,
            label: t("experts.mbtiBtn"),
            onClick: onMbti,
          },
        ]),
    {
      key: "memory",
      icon: <NotebookPen size={14} />,
      label: t("experts.memoryBtn"),
      onClick: onMemory,
    },
    {
      key: "channels",
      icon: <Route size={14} />,
      label: t("experts.channelsBtn"),
      onClick: onChannels,
    },
  ];

  return (
    <Dropdown menu={{ items }} trigger={["click"]} placement="bottomRight">
      <Tooltip title={t("common.more")} mouseEnterDelay={0.5}>
        <button
          type="button"
          className={buttonClassName}
          aria-label={t("common.more")}
        >
          <Ellipsis size={13} />
        </button>
      </Tooltip>
    </Dropdown>
  );
}
