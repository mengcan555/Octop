import { publicUrl } from "../utils/publicUrl";

/** Chat welcome and onboarding artwork (``dashboard/public/home-welcome.svg``). */
export const OCTOP_WELCOME_MASCOT_SRC = publicUrl("home-welcome.svg");

/**
 * Shared empty-state artwork (``dashboard/public/kb-not-started.svg``).
 * Prefer ``OctopEmptyMascot`` / ``EmptyState variant="mascot"`` over hardcoding.
 */
export const OCTOP_EMPTY_MASCOT_SRC = publicUrl("kb-not-started.svg");
