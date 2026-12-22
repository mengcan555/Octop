import {
  type LucideIcon,
  Box,
  Building,
  FolderOpen,
  Lamp,
  MapPinned,
  Circle as TopicTag,
  UserRoundCheck,
  Hammer,
  Calendar,
  List,
  SignpostBig,
  FileType,
} from "lucide-react";

const topicIcons: Record<string, LucideIcon> = {
  project: FolderOpen,
  concept: Lamp,
  tool: Hammer,
  person: UserRoundCheck,
  user: UserRoundCheck,
  task: List,
  decision: SignpostBig,
  fact: FileType,
  place: MapPinned,
  organization: Building,
  event: Calendar,
  object: Box,
};

export function memoryTopicIcon(type: string) {
  return topicIcons[type.toLowerCase()] ?? TopicTag;
}
