import {
  Orbit,
  BookOpenText,
  BriefcaseMedical,
  Microchip,
  FlaskConicalOff,
  School,
  Globe,
  SwatchBook,
  Scale3d,
  TerminalSquare,
  UsersRound,
  Hammer,
} from "lucide-react";

import type { AvatarPreset } from "../types";

/** Prefabricated Lucide icons for knowledge bases (``icon_name``). */
export const KNOWLEDGE_AVATAR_PRESETS: AvatarPreset[] = [
  {
    id: "book-open",
    labelKey: "knowledgeBases.iconLabels.book-open",
    Icon: BookOpenText,
    tone: "plain",
  },
  {
    id: "landmark",
    labelKey: "knowledgeBases.iconLabels.landmark",
    Icon: School,
    tone: "plain",
  },
  {
    id: "users",
    labelKey: "knowledgeBases.iconLabels.users",
    Icon: UsersRound,
    tone: "plain",
  },
  {
    id: "scale",
    labelKey: "knowledgeBases.iconLabels.scale",
    Icon: Scale3d,
    tone: "plain",
  },
  {
    id: "flask-conical",
    labelKey: "knowledgeBases.iconLabels.flask-conical",
    Icon: FlaskConicalOff,
    tone: "plain",
  },
  {
    id: "atom",
    labelKey: "knowledgeBases.iconLabels.atom",
    Icon: Orbit,
    tone: "plain",
  },
  {
    id: "wrench",
    labelKey: "knowledgeBases.iconLabels.wrench",
    Icon: Hammer,
    tone: "plain",
  },
  {
    id: "cpu",
    labelKey: "knowledgeBases.iconLabels.cpu",
    Icon: Microchip,
    tone: "plain",
  },
  {
    id: "terminal",
    labelKey: "knowledgeBases.iconLabels.terminal",
    Icon: TerminalSquare,
    tone: "plain",
  },
  {
    id: "graduation-cap",
    labelKey: "knowledgeBases.iconLabels.graduation-cap",
    Icon: School,
    tone: "plain",
  },
  {
    id: "briefcase",
    labelKey: "knowledgeBases.iconLabels.briefcase",
    Icon: BriefcaseMedical,
    tone: "plain",
  },
  {
    id: "palette",
    labelKey: "knowledgeBases.iconLabels.palette",
    Icon: SwatchBook,
    tone: "plain",
  },
  {
    id: "languages",
    labelKey: "knowledgeBases.iconLabels.languages",
    Icon: Globe,
    tone: "plain",
  },
];
