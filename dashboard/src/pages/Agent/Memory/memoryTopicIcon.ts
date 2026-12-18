import {
  type LucideIcon,
  Box,
  Building,
  FolderOpen,
  LightbulbOff,
  MapPinOff,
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
  concept: LightbulbOff,
  tool: Hammer,
  person: UserRoundCheck,
  user: UserRoundCheck,
  task: List,
  decision: SignpostBig,
  fact: FileType,
  place: MapPinOff,
  organization: Building,
  event: Calendar,
  object: Box,
};

export function memoryTopicIcon(type: string) {
  return topicIcons[type.toLowerCase()] ?? TopicTag;
}
