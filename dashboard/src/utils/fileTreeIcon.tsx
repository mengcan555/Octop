/**
 * Map workspace filenames / extensions to coloured lucide icons for file trees.
 */

import type { LucideIcon } from "lucide-react";
import {
  ArchiveRestore,
  BookOpenText,
  BoxSelect,
  CurlyBraces,
  Code,
  DatabaseZap,
  File,
  FileAudio2,
  FileCode2,
  FileJson2,
  FileType,
  FileType2,
  FileVideo2,
  FingerprintPattern,
  Globe2,
  HeartPulse,
  ImagePlus,
  KeyRound,
  Notebook,
  SwatchBook,
  MonitorPlay,
  Send,
  Scroll,
  Settings2,
  Circle,
  Table2,
  TerminalSquare,
  UserRound,
  Hammer,
} from "lucide-react";

const DEFAULT_COLOR = "var(--fn-text-tertiary)";

interface IconSpec {
  Icon: LucideIcon;
  color: string;
}

function basename(path: string): string {
  return path.split("/").filter(Boolean).pop() || path;
}

function extension(path: string): string {
  const name = basename(path);
  const dot = name.lastIndexOf(".");
  if (dot <= 0) return "";
  return name.slice(dot + 1).toLowerCase();
}

/** Canonical agent config filenames — same palette as Experts page. */
const NAME_MAP: Record<string, IconSpec> = {
  "SOUL.md": { Icon: Circle, color: "#7c3aed" },
  "IDENTITY.md": { Icon: FingerprintPattern, color: "#db2777" },
  "USER.md": { Icon: UserRound, color: "#2563eb" },
  "AGENTS.md": { Icon: BookOpenText, color: "#059669" },
  "TOOLS.md": { Icon: Hammer, color: "#f59e0b" },
  "BOOTSTRAP.md": { Icon: Send, color: "#d97706" },
  "HEARTBEAT.md": { Icon: HeartPulse, color: "#ef4444" },
  "MEMORY.md": { Icon: DatabaseZap, color: "#0891b2" },
  Makefile: { Icon: Hammer, color: "#78716c" },
  Dockerfile: { Icon: FileCode2, color: "#0ea5e9" },
};

const EXT_MAP: Record<string, IconSpec> = {
  // Docs / text
  md: { Icon: Notebook, color: "#3b82f6" },
  markdown: { Icon: Notebook, color: "#3b82f6" },
  txt: { Icon: FileType, color: "#64748b" },
  rst: { Icon: FileType, color: "#64748b" },
  pdf: { Icon: FileType, color: "#ef4444" },
  rtf: { Icon: FileType, color: "#64748b" },

  // Office
  ppt: { Icon: MonitorPlay, color: "#ea580c" },
  pptx: { Icon: MonitorPlay, color: "#ea580c" },
  pptm: { Icon: MonitorPlay, color: "#ea580c" },
  doc: { Icon: FileType2, color: "#2563eb" },
  docx: { Icon: FileType2, color: "#2563eb" },
  odt: { Icon: FileType2, color: "#2563eb" },
  xls: { Icon: File, color: "#16a34a" },
  xlsx: { Icon: File, color: "#16a34a" },
  xlsm: { Icon: File, color: "#16a34a" },
  ods: { Icon: File, color: "#16a34a" },

  // Data / config
  json: { Icon: FileJson2, color: "#ca8a04" },
  jsonl: { Icon: CurlyBraces, color: "#a16207" },
  yaml: { Icon: FileCode2, color: "#db2777" },
  yml: { Icon: FileCode2, color: "#db2777" },
  toml: { Icon: Settings2, color: "#6b7280" },
  xml: { Icon: FileCode2, color: "#ea580c" },
  csv: { Icon: Table2, color: "#16a34a" },
  tsv: { Icon: Table2, color: "#16a34a" },
  env: { Icon: KeyRound, color: "#84cc16" },

  // Scripts / shell
  sh: { Icon: TerminalSquare, color: "#22c55e" },
  bash: { Icon: TerminalSquare, color: "#22c55e" },
  zsh: { Icon: TerminalSquare, color: "#22c55e" },
  fish: { Icon: TerminalSquare, color: "#22c55e" },

  // Python / JS / TS ecosystem
  py: { Icon: Code, color: "#3572A5" },
  pyi: { Icon: Code, color: "#3572A5" },
  ipynb: { Icon: Code, color: "#3572A5" },
  js: { Icon: Code, color: "#eab308" },
  jsx: { Icon: Code, color: "#eab308" },
  mjs: { Icon: Code, color: "#eab308" },
  cjs: { Icon: Code, color: "#eab308" },
  ts: { Icon: Code, color: "#3178c6" },
  tsx: { Icon: Code, color: "#3178c6" },

  // Other languages
  go: { Icon: Code, color: "#00ADD8" },
  rs: { Icon: Code, color: "#dea584" },
  java: { Icon: Code, color: "#b07219" },
  kt: { Icon: Code, color: "#a97bff" },
  rb: { Icon: Code, color: "#cc342d" },
  php: { Icon: Code, color: "#777bb4" },
  c: { Icon: Code, color: "#555555" },
  cpp: { Icon: Code, color: "#f34b7d" },
  h: { Icon: Code, color: "#555555" },
  cs: { Icon: Code, color: "#178600" },
  swift: { Icon: Code, color: "#fa7343" },
  lua: { Icon: Code, color: "#000080" },
  r: { Icon: Code, color: "#276dc3" },
  sql: { Icon: DatabaseZap, color: "#336791" },

  // Web
  html: { Icon: Globe2, color: "#e44d26" },
  htm: { Icon: Globe2, color: "#e44d26" },
  css: { Icon: SwatchBook, color: "#264de4" },
  scss: { Icon: SwatchBook, color: "#cd6799" },
  less: { Icon: SwatchBook, color: "#1d365d" },
  vue: { Icon: Code, color: "#42b883" },
  svelte: { Icon: Code, color: "#ff3e00" },

  // Logs / misc
  log: { Icon: Scroll, color: "#94a3b8" },

  // Media
  png: { Icon: File, color: "#8b5cf6" },
  jpg: { Icon: File, color: "#8b5cf6" },
  jpeg: { Icon: File, color: "#8b5cf6" },
  gif: { Icon: File, color: "#8b5cf6" },
  svg: { Icon: ImagePlus, color: "#8b5cf6" },
  webp: { Icon: File, color: "#8b5cf6" },
  ico: { Icon: File, color: "#8b5cf6" },
  mp4: { Icon: FileVideo2, color: "#7c3aed" },
  webm: { Icon: FileVideo2, color: "#7c3aed" },
  mov: { Icon: FileVideo2, color: "#7c3aed" },
  mp3: { Icon: FileAudio2, color: "#0d9488" },
  wav: { Icon: FileAudio2, color: "#0d9488" },
  m4a: { Icon: FileAudio2, color: "#0d9488" },

  // 3D models
  glb: { Icon: BoxSelect, color: "#0ea5e9" },
  gltf: { Icon: BoxSelect, color: "#0ea5e9" },
  stl: { Icon: BoxSelect, color: "#0ea5e9" },
  obj: { Icon: BoxSelect, color: "#0ea5e9" },
  fbx: { Icon: BoxSelect, color: "#0ea5e9" },

  // Archives
  zip: { Icon: File, color: "#78716c" },
  tar: { Icon: File, color: "#78716c" },
  gz: { Icon: File, color: "#78716c" },
  tgz: { Icon: File, color: "#78716c" },
  "7z": { Icon: File, color: "#78716c" },
  rar: { Icon: ArchiveRestore, color: "#78716c" },
};

function resolveSpec(path: string): IconSpec {
  const name = basename(path);
  const byName = NAME_MAP[name];
  if (byName) return byName;

  const ext = extension(path);
  if (ext && EXT_MAP[ext]) return EXT_MAP[ext];

  return { Icon: FileType, color: DEFAULT_COLOR };
}

export function fileTreeIcon(path: string, size = 13) {
  const { Icon, color } = resolveSpec(path);
  return <Icon size={size} color={color} strokeWidth={2} aria-hidden />;
}

/** Icon component + color for a path (useful for card badges). */
export function fileTreeIconSpec(path: string): IconSpec {
  return resolveSpec(path);
}
