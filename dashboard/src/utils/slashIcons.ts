import type { LucideIcon } from "lucide-react";
import {
  ActivitySquare,
  ArchiveRestore,
  ArrowRightLeft,
  ChartColumn,
  BotMessageSquare,
  CircleQuestionMark,
  Clock3,
  HandCoins,
  Microchip,
  ListTree,
  MapPin,
  Pin,
  RefreshCcw,
  Circle,
  SquareCheck,
  Trash,
  TypeOutline,
  Undo,
  Bolt,
} from "lucide-react";

export const SLASH_ICONS: Record<string, LucideIcon> = {
  ActivitySquare,
  ArchiveRestore,
  ArrowRightLeft,
  ChartColumn,
  BotMessageSquare,
  CircleQuestionMark,
  Clock3,
  HandCoins,
  Microchip,
  ListTree,
  PinOff: MapPin,
  Pin,
  RefreshCcw,
  Circle,
  SquareCheck,
  Trash,
  TypeOutline,
  Undo,
  ZapOff: Bolt,
};

export function resolveSlashIcon(name: string): LucideIcon {
  return SLASH_ICONS[name] ?? Bolt;
}
