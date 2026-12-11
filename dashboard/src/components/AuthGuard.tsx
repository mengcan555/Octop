import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { clearAuthToken } from "../api/request";
import { authApi, type OctopUser } from "../api/modules/auth";
import { applyUserLocale } from "../utils/locale";
import { isNetworkFetchError } from "../utils/networkError";
import { CurrentUserProvider } from "../hooks/useCurrentUser";
import { useTheme } from "../context/ThemeContext";
import BootOfflinePanel from "./BootOfflinePanel";
import BrandLoading from "./BrandLoading";
import { redirectToChenmingPortalIfKnown } from "../utils/chenmingPortal";

interface AuthGuardProps {
  children: React.ReactNode;
}

/**
 * Gate every protected route on (a) the initial admin existing and
 * (b) a session the API accepts. The access JWT lives in the HttpOnly
 * cookie ``octop_access_token``, so this gate always asks ``/auth/me``
 * instead of looking in sessionStorage.
 *
 * Always wait for ``/api/setup/status`` and ``/auth/me`` before mounting
 * children. Optimistic shell render with a stale session would fire
 * ``/api/agents`` / capabilities / update probes and get 503'd by setup
 * lockdown on first boot.
 *
 * When unauthenticated we must NOT render children: MainLayout / AgentProvider
 * would fire authenticated APIs, trip the 401 interceptor, and race the
 * navigate back to ``/login``.
 *
 * When the backend is unreachable (offline / Failed to fetch), show an
 * explicit offline panel with Retry instead of mounting a blank shell.
 *
 * Auth is checked on mount and on explicit offline retry only. Do not put
 * ``navigate`` in the effect deps: under ``BrowserRouter``, React Router's
 * navigate identity changes with the location, which would re-run the gate
 * on every sidebar click and flash a full-page spinner.
 */
export default function AuthGuard({ children }: AuthGuardProps) {
  const navigate = useNavigate();
  const navigateRef = useRef(navigate);
  navigateRef.current = navigate;

  const [checking, setChecking] = useState(true);
  const [authed, setAuthed] = useState(false);
  const [user, setUser] = useState<OctopUser | null>(null);
  const { bindUser } = useTheme();
  useEffect(() => {
    bindUser(user?.id ?? null);
    return () => bindUser(null);
  }, [user?.id, bindUser]);
  const [offline, setOffline] = useState(false);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    let cancelled = false;

    const check = async () => {
      setOffline(false);
      try {
        const status = await authApi.getAuthStatus();

        // No admin yet → push to setup wizard; drop any leftover JWT from a
        // previous install so background prefetch cannot stampede lockdown.
        if (status.setup_required) {
          clearAuthToken();
          if (!cancelled) navigateRef.current("/setup", { replace: true });
          return;
        }

        // Setup done. The access cookie is HttpOnly, so /auth/me is the check.
        // A 401 here means there is no session; send the user back to the
        // Chenming portal they came from, or Octop /login if none was stored.
        try {
          const me = await authApi.me();
          await applyUserLocale(me.locale);
          if (!cancelled) {
            setUser(me);
            setAuthed(true);
            setChecking(false);
          }
        } catch (err) {
          if (cancelled) return;
          if (isNetworkFetchError(err)) {
            setOffline(true);
            setChecking(false);
            setAuthed(false);
            return;
          }
          setAuthed(false);
          if (redirectToChenmingPortalIfKnown()) return;
          navigateRef.current("/login", { replace: true });
        }
      } catch (err) {
        if (cancelled) return;
        // Backend unreachable (or setup/status otherwise failed) — do not
        // mount MainLayout with a null user (that produced a blank white
        // shell with no recovery action).
        void err;
        setOffline(true);
        setChecking(false);
        setAuthed(false);
      }
    };

    void check();
    return () => {
      cancelled = true;
    };
  }, [retryKey]);

  if (offline) {
    return (
      <BootOfflinePanel
        onRetry={() => {
          setChecking(true);
          setAuthed(false);
          setOffline(false);
          setRetryKey((k) => k + 1);
        }}
      />
    );
  }

  if (checking || !authed) {
    return <BrandLoading viewport />;
  }

  return (
    <CurrentUserProvider user={user} setUser={setUser}>
      {children}
    </CurrentUserProvider>
  );
}
