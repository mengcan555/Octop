import {
  BookOpenText,
  Microchip,
  ChartNetwork,
  Package2,
  SwatchBook,
  Pen,
  ShieldPlus,
  Circle,
  TerminalSquare,
  Hammer,
  ZapOff,
} from "lucide-react";

import type { AvatarPreset } from "../types";

/** Prefabricated Lucide icons for skill packages (``icon_name``). */
export const SKILL_PACKAGE_AVATAR_PRESETS: AvatarPreset[] = [
  {
    id: "package",
    labelKey: "avatarPicker.presets.skill.package",
    Icon: Package2,
    tone: "plain",
  },
  {
    id: "sparkles",
    labelKey: "experts.iconLabels.sparkles",
    Icon: Circle,
    tone: "plain",
  },
  {
    id: "zap",
    labelKey: "experts.iconLabels.zap",
    Icon: ZapOff,
    tone: "plain",
  },
  {
    id: "pen-tool",
    labelKey: "experts.iconLabels.pen-tool",
    Icon: Pen,
    tone: "plain",
  },
  {
    id: "cpu",
    labelKey: "experts.iconLabels.cpu",
    Icon: Microchip,
    tone: "plain",
  },
  {
    id: "terminal",
    labelKey: "experts.iconLabels.terminal",
    Icon: TerminalSquare,
    tone: "plain",
  },
  {
    id: "wrench",
    labelKey: "experts.iconLabels.wrench",
    Icon: Hammer,
    tone: "plain",
  },
  {
    id: "book-open",
    labelKey: "experts.iconLabels.book-open",
    Icon: BookOpenText,
    tone: "plain",
  },
  {
    id: "palette",
    labelKey: "experts.iconLabels.palette",
    Icon: SwatchBook,
    tone: "plain",
  },
  {
    id: "network",
    labelKey: "experts.iconLabels.network",
    Icon: ChartNetwork,
    tone: "plain",
  },
  {
    id: "shield-check",
    labelKey: "experts.iconLabels.shield-check",
    Icon: ShieldPlus,
    tone: "plain",
  },
];
