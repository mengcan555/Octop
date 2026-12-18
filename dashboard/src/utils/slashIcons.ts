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
  PinOff,
  Pin,
  RefreshCcw,
  Circle,
  SquareCheck,
  Trash,
  TypeOutline,
  Undo,
  ZapOff,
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
  PinOff,
  Pin,
  RefreshCcw,
  Circle,
  SquareCheck,
  Trash,
  TypeOutline,
  Undo,
  ZapOff,
};

export function resolveSlashIcon(name: string): LucideIcon {
  return SLASH_ICONS[name] ?? ZapOff;
}
