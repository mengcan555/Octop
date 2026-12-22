import type { LucideIcon } from "lucide-react";
import {
  AppWindowMac,
  BookOpenText,
  BoxSelect,
  BrainCircuit,
  Calendar,
  CircleQuestionMark,
  Clock3,
  Code,
  ScanEye,
  FileKey2,
  File,
  FileSearch2,
  FileType,
  FolderOpen,
  Globe2,
  HeartHandshake,
  ImagePlus,
  LibraryBig,
  List,
  MessageCircleMore,
  MonitorSmartphone,
  Mouse,
  Move3d,
  PenLine,
  PlayCircle,
  Plug2,
  PlusCircle,
  SearchCheck,
  SendHorizontal,
  SmartphoneNfc,
  TerminalSquare,
  Trash,
  UsersRound,
  Videotape,
  Hammer,
} from "lucide-react";

/** Lucide icons for built-in harness / Octop host tools. */
export const BUILTIN_TOOL_ICONS: Record<string, LucideIcon> = {
  ls: FolderOpen,
  read_file: FileSearch2,
  write_file: File,
  edit_file: PenLine,
  glob: SearchCheck,
  grep: FileType,
  execute: TerminalSquare,
  write_todos: List,
  task: UsersRound,
  current_time: Clock3,
  web_fetch: Globe2,
  browser_use: AppWindowMac,
  desktop_screenshot: MonitorSmartphone,
  send_file_to_user: SendHorizontal,
  read_env_file: FileKey2,
  write_env_file: FileKey2,
  ask_user_question: CircleQuestionMark,
  tavily_search: Globe2,
  brave_search: Globe2,
  deepseek_search: Globe2,
  google_search: Globe2,
  kimi_search: Globe2,
  yuanbao_search: Globe2,
  searchfree_search: Globe2,
  generate_image: ImagePlus,
  generate_video: Videotape,
  generate_3d: BoxSelect,
  memory_search: BrainCircuit,
  memory_get: BookOpenText,
  acp_runner: Plug2,
  cronjob_list: List,
  cronjob_get: ScanEye,
  cronjob_create: PlusCircle,
  cronjob_update: Calendar,
  cronjob_delete: Trash,
  cronjob_run_now: PlayCircle,
  search_knowledge: LibraryBig,
  mobile_screenshot: SmartphoneNfc,
  mobile_tap: Mouse,
  mobile_swipe: Move3d,
  mobile_launch_app: AppWindowMac,
  mobile_ui_dump: Code,
  mobile_handoff_to_user: HeartHandshake,
  agent_list: UsersRound,
  ask_agent: MessageCircleMore,
};

function toolNameBase(name: string): string {
  const trimmed = name.trim();
  const slash = trimmed.lastIndexOf("/");
  return slash >= 0 ? trimmed.slice(slash + 1) : trimmed;
}

/** Resolve a Lucide icon for a built-in tool; unknown tools fall back to wrench. */
export function builtinToolIcon(toolName: string): LucideIcon {
  const base = toolNameBase(toolName).toLowerCase();
  return BUILTIN_TOOL_ICONS[base] ?? Hammer;
}
