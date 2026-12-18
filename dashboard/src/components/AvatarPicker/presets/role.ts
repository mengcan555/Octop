import {
  Code,
  Settings,
  Gem,
  PenLine,
  School,
  MegaphoneOff,
  ChartPie,
  UsersRound,
} from "lucide-react";

import type { AvatarPreset } from "../types";

/** Prefabricated Lucide icons for admin roles. */
export const ROLE_AVATAR_PRESETS: AvatarPreset[] = [
  {
    id: "member",
    labelKey: "adminUsers.avatarIconMember",
    Icon: UsersRound,
    tone: "plain",
  },
  {
    id: "award",
    labelKey: "adminUsers.avatarIconAward",
    Icon: Gem,
    tone: "plain",
  },
  {
    id: "terminal",
    labelKey: "adminUsers.avatarIconTerminal",
    Icon: Code,
    tone: "plain",
  },
  {
    id: "pen",
    labelKey: "adminUsers.avatarIconPen",
    Icon: PenLine,
    tone: "plain",
  },
  {
    id: "chart",
    labelKey: "adminUsers.avatarIconChart",
    Icon: ChartPie,
    tone: "plain",
  },
  {
    id: "headset",
    labelKey: "adminUsers.avatarIconHeadset",
    Icon: MegaphoneOff,
    tone: "plain",
  },
  {
    id: "wrench",
    labelKey: "adminUsers.avatarIconWrench",
    Icon: Settings,
    tone: "plain",
  },
  {
    id: "scale",
    labelKey: "adminUsers.avatarIconScale",
    Icon: School,
    tone: "plain",
  },
];
