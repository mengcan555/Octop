import { navAllowed, type PermissionHolder } from "../../utils/permissions";

export type OnboardingStepKey =
  | "chat"
  | "experts"
  | "models"
  | "channels"
  | "knowledgeBases"
  | "skillPackages";

export interface OnboardingStep {
  key: OnboardingStepKey;
  /** Page the tour opens for this step. */
  path: string;
  /** Sidebar item (``data-nav-key``) the tour spotlights on that page. */
  navKey: string;
  /** Copy variant under ``onboarding.steps.<key>``. */
  variant: "default" | "member";
}

/**
 * Tour steps, filtered to the pages this user can open.
 *
 * A step is omitted when the user cannot open that page. Chat stays, because
 * it has no separate permission gate. Experts comes first, matching the sidebar.
 */
export function buildOnboardingSteps(
  user: PermissionHolder | null | undefined,
): OnboardingStep[] {
  const steps: OnboardingStep[] = [];
  if (navAllowed(user, "experts")) {
    steps.push({
      key: "experts",
      path: "/experts",
      navKey: "experts",
      variant: "default",
    });
  }
  steps.push({
    key: "chat",
    path: "/chat",
    navKey: "chat",
    variant: "default",
  });
  if (navAllowed(user, "models")) {
    steps.push({
      key: "models",
      path: "/admin/models",
      navKey: "models",
      variant: "default",
    });
  }
  if (navAllowed(user, "channels")) {
    steps.push({
      key: "channels",
      path: "/personalization/channels",
      navKey: "channels",
      variant: "default",
    });
  }
  if (navAllowed(user, "knowledge-bases")) {
    steps.push({
      key: "knowledgeBases",
      path: "/knowledge-bases",
      navKey: "knowledge-bases",
      variant: "default",
    });
  }
  if (navAllowed(user, "skill-packages")) {
    steps.push({
      key: "skillPackages",
      path: "/skill-packages",
      navKey: "skill-packages",
      variant: "default",
    });
  }
  return steps;
}
