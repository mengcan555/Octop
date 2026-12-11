import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { UNAUTHORIZED_EVENT } from "../api/request";
import { redirectToChenmingPortalIfKnown } from "../utils/chenmingPortal";

/**
 * Route an expired session away through the router.
 *
 * Claiming the event (``preventDefault``) keeps ``request.ts`` from doing a
 * full-page navigation, which would abort every in-flight lazy chunk and leave
 * the user staring at a blank page. Browser users go back to the Chenming
 * portal; desktop still uses Octop /login.
 */
export function useUnauthorizedRedirect(): void {
  const navigate = useNavigate();

  useEffect(() => {
    const handler = (event: Event) => {
      event.preventDefault();
      if (redirectToChenmingPortalIfKnown()) return;
      navigate("/login", { replace: true });
    };
    window.addEventListener(UNAUTHORIZED_EVENT, handler);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, handler);
  }, [navigate]);
}
