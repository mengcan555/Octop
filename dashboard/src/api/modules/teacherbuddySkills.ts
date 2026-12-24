import { request } from "../request";
import type { SkillPackageDetail } from "../types/skillPackage";

export interface TeacherBuddySkill {
  id: string;
  version: string;
  name: string;
  description: string;
}

export interface TeacherBuddySkillList {
  configured: boolean;
  skills: TeacherBuddySkill[];
}

export const teacherbuddySkillsApi = {
  listTemplates: () => request<TeacherBuddySkillList>("/teacherbuddy-skills"),

  listShare: () => request<TeacherBuddySkillList>("/teacherbuddy-shared-skills"),

  addTemplate: (skillId: string) =>
    request<SkillPackageDetail>(
      `/teacherbuddy-skills/${encodeURIComponent(skillId)}`,
      { method: "POST" },
    ),

  addShare: (skillId: string) =>
    request<SkillPackageDetail>(
      `/teacherbuddy-shared-skills/${encodeURIComponent(skillId)}`,
      { method: "POST" },
    ),
};
