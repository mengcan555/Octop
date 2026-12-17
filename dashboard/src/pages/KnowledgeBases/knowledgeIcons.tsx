/**
 * Curated icons for knowledge bases (humanities, science, tech, …).
 * Separate from expert icons so the create form stays focused.
 */

import type { ReactNode } from "react";
import {
  Orbit,
  BookOpenText,
  BriefcaseMedical,
  Microchip,
  FlaskConicalOff,
  School,
  Globe,
  Layers2,
  SwatchBook,
  Scale3d,
  TerminalSquare,
  UsersRound,
  Hammer,
} from "lucide-react";

import { useAuthImageSrc } from "../../hooks/useAuthImageSrc";

export const KNOWLEDGE_ICON_NAMES = [
  "book-open",
  "landmark",
  "users",
  "scale",
  "flask-conical",
  "atom",
  "wrench",
  "cpu",
  "terminal",
  "graduation-cap",
  "briefcase",
  "palette",
  "languages",
] as const;

export type KnowledgeIconName = (typeof KNOWLEDGE_ICON_NAMES)[number];

const iconMap: Record<KnowledgeIconName, (size: number) => ReactNode> = {
  "book-open": (size) => <BookOpenText size={size} />,
  landmark: (size) => <School size={size} />,
  users: (size) => <UsersRound size={size} />,
  scale: (size) => <Scale3d size={size} />,
  "flask-conical": (size) => <FlaskConicalOff size={size} />,
  atom: (size) => <Orbit size={size} />,
  wrench: (size) => <Hammer size={size} />,
  cpu: (size) => <Microchip size={size} />,
  terminal: (size) => <TerminalSquare size={size} />,
  "graduation-cap": (size) => <School size={size} />,
  briefcase: (size) => <BriefcaseMedical size={size} />,
  palette: (size) => <SwatchBook size={size} />,
  languages: (size) => <Globe size={size} />,
};

export function knowledgeIconForName(
  name: string | null | undefined,
  size = 18,
): ReactNode {
  if (!name) return <Layers2 size={size} />;
  const fn = iconMap[name as KnowledgeIconName];
  return fn ? fn(size) : <Layers2 size={size} />;
}

/** Portrait when ``iconUrl`` is set; otherwise the Lucide ``iconName`` glyph. */
export function KnowledgeBaseAvatar({
  iconUrl,
  iconName,
  size = 18,
  className,
}: {
  iconUrl?: string | null;
  iconName?: string | null;
  size?: number;
  className?: string;
}) {
  const trimmed = iconUrl?.trim() || "";
  const { src, loadState } = useAuthImageSrc(trimmed);
  if (trimmed && loadState === "ready" && src) {
    return (
      <img
        src={src}
        alt=""
        className={className}
        style={{
          width: size,
          height: size,
          borderRadius: Math.max(4, Math.round(size / 4)),
          objectFit: "cover",
          display: "block",
        }}
      />
    );
  }
  return knowledgeIconForName(iconName, size);
}
