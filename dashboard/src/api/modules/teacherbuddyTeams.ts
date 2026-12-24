import { request } from "../request";

export interface TeacherBuddyTeam {
  id: string;
  version: string;
  label: { zh?: string; en?: string };
  description: { zh?: string; en?: string };
  welcome_message: { zh?: string; en?: string };
  members: string[];
}

export interface TeacherBuddyTeamList {
  configured: boolean;
  teams: TeacherBuddyTeam[];
}

export const teacherbuddyTeamsApi = {
  listTemplates: () => request<TeacherBuddyTeamList>("/teacherbuddy-teams"),

  listShare: () => request<TeacherBuddyTeamList>("/teacherbuddy-shared-teams"),

  createFromShare: (teamId: string) =>
    request<unknown>(
      `/teacherbuddy-shared-teams/${encodeURIComponent(teamId)}`,
      { method: "POST" },
    ),
};
