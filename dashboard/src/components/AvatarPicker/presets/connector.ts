import {
  BotMessageSquare,
  CableCar,
  Microchip,
  Globe2,
  Plug2,
  ServerOff,
  Circle,
  TerminalSquare,
  Hammer,
} from "lucide-react";

import type { AvatarPreset } from "../types";

/** Prefabricated icons for a user-defined connector (``avatar_icon``). */
export const CONNECTOR_AVATAR_PRESETS: AvatarPreset[] = [
  {
    id: "plug",
    labelKey: "connectors.customMcp.iconLabels.plug",
    Icon: Plug2,
    tone: "plain",
  },
  {
    id: "cable",
    labelKey: "connectors.customMcp.iconLabels.cable",
    Icon: CableCar,
    tone: "plain",
  },
  {
    id: "globe",
    labelKey: "experts.iconLabels.globe",
    Icon: Globe2,
    tone: "plain",
  },
  {
    id: "server",
    labelKey: "experts.iconLabels.server",
    Icon: ServerOff,
    tone: "plain",
  },
  {
    id: "bot",
    labelKey: "connectors.customMcp.iconLabels.bot",
    Icon: BotMessageSquare,
    tone: "plain",
  },
  {
    id: "wrench",
    labelKey: "experts.iconLabels.wrench",
    Icon: Hammer,
    tone: "plain",
  },
  {
    id: "terminal",
    labelKey: "experts.iconLabels.terminal",
    Icon: TerminalSquare,
    tone: "plain",
  },
  {
    id: "cpu",
    labelKey: "experts.iconLabels.cpu",
    Icon: Microchip,
    tone: "plain",
  },
  {
    id: "sparkles",
    labelKey: "experts.iconLabels.sparkles",
    Icon: Circle,
    tone: "plain",
  },
];
