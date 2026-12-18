/**
 * iconForName — map an expert's ``icon_name`` (a free-form string from the
 * manifest, e.g. ``"cpu"``, ``"trending-up"``, ``"baby"``) to a lucide-react
 * icon node. Returns a sensible default (``Layers``) when the key is missing
 * or unknown so cards never render blank.
 *
 * Ported from finnie's SceneTabContent + Personalization page so the octop
 * Experts page presents the same colourful, themed iconography.
 */

import type { ReactNode } from "react";
import { useEffect, useRef, useState } from "react";
import {
  Circle,
  Globe2,
  BookOpenText,
  UserRound,
  Send,
  FingerprintPattern,
  FileType,
  VideoOff,
  SwatchBook,
  TrendingDown,
  Pen,
  ChartCandlestick,
  House,
  PersonStanding,
  MessageSquareText,
  Microchip,
  ServerOff,
  Hammer,
  HeartPulse,
  Layers2,
  MailPlus,
  ZapOff,
  TerminalSquare,
  List,
  MonitorPlay,
  ActivitySquare,
  HardHat,
  BellRing,
  ChartColumn,
  ChartNetwork,
  ShieldPlus,
  RefreshCcw,
  UtensilsCrossed,
  CupSoda,
  ShoppingCart,
  UsersRound,
  Cloud,
  CloudSun,
  Laptop2,
  MonitorSmartphone,
  WifiOff,
  Radio,
  SatelliteDish,
  MapPinOff,
} from "lucide-react";
import { useAuthImageSrc } from "../../../hooks/useAuthImageSrc";
import { needsAuthBlobFetch } from "../../../utils/toolMediaBlocks";
import styles from "./iconForName.module.less";

const iconMap: Record<string, (size: number) => ReactNode> = {
  sparkles: (size) => <Circle size={size} />,
  globe: (size) => <Globe2 size={size} />,
  "book-open": (size) => <BookOpenText size={size} />,
  user: (size) => <UserRound size={size} />,
  users: (size) => <UsersRound size={size} />,
  rocket: (size) => <Send size={size} />,
  fingerprint: (size) => <FingerprintPattern size={size} />,
  "file-text": (size) => <FileType size={size} />,
  video: (size) => <VideoOff size={size} />,
  palette: (size) => <SwatchBook size={size} />,
  "trending-up": (size) => <TrendingDown size={size} />,
  "pen-tool": (size) => <Pen size={size} />,
  "candlestick-chart": (size) => <ChartCandlestick size={size} />,
  home: (size) => <House size={size} />,
  baby: (size) => <PersonStanding size={size} />,
  "message-square": (size) => <MessageSquareText size={size} />,
  cpu: (size) => <Microchip size={size} />,
  server: (size) => <ServerOff size={size} />,
  wrench: (size) => <Hammer size={size} />,
  heart: (size) => <HeartPulse size={size} />,
  mail: (size) => <MailPlus size={size} />,
  zap: (size) => <ZapOff size={size} />,
  terminal: (size) => <TerminalSquare size={size} />,
  "list-todo": (size) => <List size={size} />,
  presentation: (size) => <MonitorPlay size={size} />,
  activity: (size) => <ActivitySquare size={size} />,
  "hard-drive": (size) => <HardHat size={size} />,
  "bar-chart-3": (size) => <ChartColumn size={size} />,
  network: (size) => <ChartNetwork size={size} />,
  "shield-check": (size) => <ShieldPlus size={size} />,
  "refresh-cw": (size) => <RefreshCcw size={size} />,
  utensils: (size) => <UtensilsCrossed size={size} />,
  bell: (size) => <BellRing size={size} />,
  coffee: (size) => <CupSoda size={size} />,
  "shopping-bag": (size) => <ShoppingCart size={size} />,
  cloudy: (size) => <Cloud size={size} strokeWidth={1.75} />,
  cloud: (size) => <CloudSun size={size} strokeWidth={1.75} />,
  "cloud-cog": (size) => <Cloud size={size} strokeWidth={1.75} />,
  laptop: (size) => <Laptop2 size={size} strokeWidth={1.75} />,
  monitor: (size) => <MonitorSmartphone size={size} strokeWidth={1.75} />,
  wifi: (size) => <WifiOff size={size} strokeWidth={1.75} />,
  "radio-tower": (size) => <Radio size={size} strokeWidth={1.75} />,
  satellite: (size) => <SatelliteDish size={size} strokeWidth={1.75} />,
  "map-pin": (size) => <MapPinOff size={size} strokeWidth={1.75} />,
};

export const EXPERT_ICON_NAMES = Object.keys(iconMap);

export function iconForName(
  name: string | null | undefined,
  size = 22,
): ReactNode {
  if (!name) return <Layers2 size={size} />;
  const fn = iconMap[name];
  return fn ? fn(size) : <Layers2 size={size} />;
}

/** Prefer a remote ``icon_url`` (SkillHub / market) or uploaded avatar over Lucide. */
export function ExpertIcon({
  iconUrl,
  iconName,
  size = 22,
  className,
}: {
  iconUrl?: string | null;
  iconName?: string | null;
  size?: number;
  className?: string;
}): ReactNode {
  const url = resolveExpertAvatarUrl(iconUrl);
  if (url) {
    return (
      <ExpertIconImage
        url={url}
        iconName={iconName}
        size={size}
        className={className}
      />
    );
  }
  return iconForName(iconName, size);
}

/**
 * Encode the agent-id segment in ``/api/agents/{id}/…`` URLs.
 * Bridge shadow ids contain ``:`` and must match chat WS / threads encoding.
 */
export function normalizeAgentScopedApiUrl(url: string): string {
  const trimmed = url.trim();
  if (!trimmed) return trimmed;
  try {
    const abs = trimmed.startsWith("http")
      ? new URL(trimmed)
      : new URL(trimmed, "http://octop.local");
    const match = abs.pathname.match(/^(\/api\/agents\/)([^/]+)(\/.*)?$/);
    if (!match) return trimmed;
    let agentId = match[2];
    try {
      agentId = decodeURIComponent(agentId);
    } catch {
      /* keep raw */
    }
    const path = `${match[1]}${encodeURIComponent(agentId)}${match[3] || ""}`;
    if (trimmed.startsWith("http")) {
      abs.pathname = path;
      return abs.toString();
    }
    return `${path}${abs.search}${abs.hash}`;
  } catch {
    return trimmed;
  }
}

/** Trust the API ``icon_url``; do not invent scene portraits on the client. */
export function resolveExpertAvatarUrl(iconUrl?: string | null): string | null {
  const url = iconUrl?.trim() || "";
  if (!url) return null;
  if (url.startsWith("/api/agents/")) {
    return normalizeAgentScopedApiUrl(url);
  }
  return url;
}

function ExpertIconImage({
  url,
  iconName,
  size,
  className,
}: {
  url: string;
  iconName?: string | null;
  size: number;
  className?: string;
}) {
  const { src, loadState } = useAuthImageSrc(url);
  const [imgFailed, setImgFailed] = useState(false);
  const [shown, setShown] = useState(false);
  const fadeRef = useRef(false);
  const seenUrl = useRef(url);
  useEffect(() => {
    setImgFailed(false);
  }, [url]);
  if (seenUrl.current !== url) {
    seenUrl.current = url;
    fadeRef.current = loadState === "loading";
  } else if (loadState === "loading") {
    fadeRef.current = true;
  }
  const reveal = loadState === "ready" && Boolean(src) && !imgFailed;
  useEffect(() => {
    if (!reveal || !fadeRef.current) {
      setShown(false);
      return;
    }
    const frame = requestAnimationFrame(() => setShown(true));
    return () => cancelAnimationFrame(frame);
  }, [reveal, src]);
  if (loadState === "error" || imgFailed) {
    return iconForName(iconName, size);
  }
  const cover =
    needsAuthBlobFetch(url) ||
    url.startsWith("blob:") ||
    url.includes("/experts/avatars/");
  // When a fill class is provided (e.g. list/card portrait slot), stretch
  // the fade frame to the parent instead of a fixed ``size`` so uploads
  // match Lucide presets in the 44px catalog chrome.
  const fillSlot = Boolean(className);
  const imageClass = [
    fadeRef.current ? (shown ? styles.photoShown : styles.photo) : styles.still,
    className,
  ]
    .filter((item): item is string => Boolean(item))
    .join(" ");
  return (
    <span
      className={styles.frame}
      style={
        fillSlot
          ? { width: "100%", height: "100%" }
          : { width: size, height: size }
      }
      aria-hidden
    >
      {reveal ? null : <span className={styles.pending} />}
      {reveal ? (
        <img
          src={src}
          alt=""
          className={imageClass}
          onError={() => setImgFailed(true)}
          style={{ objectFit: cover ? "cover" : "contain" }}
        />
      ) : null}
    </span>
  );
}

/**
 * Per-file icon + colour metadata, keyed by canonical filenames (SOUL.md,
 * IDENTITY.md, …). Mirrors finnie's ``CARD_META`` so the file list shows
 * the same colour-coded badges users already recognise from the
 * Personalization page.
 *
 * Unknown filenames render a neutral ``FileText`` badge.
 */
export interface FileMeta {
  icon: ReactNode;
  color: string;
  label: string;
}

type Translator = (key: string) => string;

const FILE_META_MAP: Record<
  string,
  { icon: ReactNode; color: string; labelKey: string }
> = {
  "SOUL.md": {
    icon: <Circle size={20} />,
    color: "#7c3aed",
    labelKey: "experts.fileLabel.soul",
  },
  "IDENTITY.md": {
    icon: <FingerprintPattern size={20} />,
    color: "#db2777",
    labelKey: "experts.fileLabel.identity",
  },
  "USER.md": {
    icon: <UserRound size={20} />,
    color: "#2563eb",
    labelKey: "experts.fileLabel.user",
  },
  "AGENTS.md": {
    icon: <BookOpenText size={20} />,
    color: "#059669",
    labelKey: "experts.fileLabel.agents",
  },
  "TOOLS.md": {
    icon: <Hammer size={20} />,
    color: "#f59e0b",
    labelKey: "experts.fileLabel.tools",
  },
  "BOOTSTRAP.md": {
    icon: <Send size={20} />,
    color: "#d97706",
    labelKey: "experts.fileLabel.bootstrap",
  },
  "HEARTBEAT.md": {
    icon: <HeartPulse size={20} />,
    color: "#ef4444",
    labelKey: "experts.fileLabel.heartbeat",
  },
  "SKILL.md": {
    icon: <ZapOff size={20} />,
    color: "#8b5cf6",
    labelKey: "experts.fileLabel.skill",
  },
  "MEMORY.md": {
    icon: <Layers2 size={20} />,
    color: "#0891b2",
    labelKey: "experts.fileLabel.memory",
  },
  "PROACTIVE.md": {
    icon: <BellRing size={20} />,
    color: "#f97316",
    labelKey: "experts.fileLabel.proactive",
  },
};

export function metaForFile(
  path: string,
  t: Translator,
  fallbackColor?: string | null,
): FileMeta {
  const hit = FILE_META_MAP[path];
  if (hit) return { icon: hit.icon, color: hit.color, label: t(hit.labelKey) };
  return {
    icon: <FileType size={20} />,
    color: fallbackColor || "#6366f1",
    label: path.replace(/\.md$/i, ""),
  };
}
