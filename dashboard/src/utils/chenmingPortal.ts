import { isDesktopShell } from "./desktopBridge";

/** 尘明跳过来时写入，token 过期读这个地址回跳。 */
export const CHENMING_PORTAL_HOST_KEY = "chenming_portal_host";

const CHENMING_SUFFIX = ".chenmingedu.com";

function productHosts(): string[] {
  return ["teacher", "expert", "org", "research", "teaching", "ai"];
}

function currentHostname(): string {
  try {
    return String(window.location.hostname || "").toLowerCase();
  } catch {
    return "";
  }
}

/** 区域/高校门户域，排除教师、专家、机构、教研、TeacherBuddy 自身。 */
export function normalizeChenmingPortalHost(raw?: string | null): string | null {
  if (!raw || typeof raw !== "string") return null;
  let host = raw.trim().toLowerCase();
  host = host.replace(/^https?:\/\//, "").split("/")[0].split(":")[0];
  if (!host.endsWith(CHENMING_SUFFIX)) return null;
  if (host === currentHostname()) return null;
  const prefix = host.slice(0, -CHENMING_SUFFIX.length);
  if (productHosts().some((name) => prefix === name || prefix.startsWith(`${name}-`) || prefix.startsWith(`${name}.`))) {
    return null;
  }
  return host;
}

function readQueryPortalHost(): string | null {
  try {
    const search = window.location.search || "";
    const params = new URLSearchParams(search);
    return normalizeChenmingPortalHost(
      params.get("portal_host") || params.get("portal"),
    );
  } catch {
    return null;
  }
}

function readReferrerPortalHost(): string | null {
  try {
    const referrer = document.referrer;
    if (!referrer) return null;
    return normalizeChenmingPortalHost(new URL(referrer).hostname);
  } catch {
    return null;
  }
}

function readStoredPortalHost(): string | null {
  try {
    return normalizeChenmingPortalHost(
      sessionStorage.getItem(CHENMING_PORTAL_HOST_KEY),
    );
  } catch {
    return null;
  }
}

export function saveChenmingPortalHost(host: string): void {
  const normalized = normalizeChenmingPortalHost(host);
  if (!normalized) return;
  try {
    sessionStorage.setItem(CHENMING_PORTAL_HOST_KEY, normalized);
  } catch {
    /* private mode */
  }
}

function portalProtocol(host: string): string {
  return host.includes("-dev") || host === "localhost" || host === "127.0.0.1"
    ? "http:"
    : "https:";
}

/** sessionStorage 没有门户时，只用打包进前端的 VITE_DEFAULT_PORTAL_ORIGIN。 */
export function resolveDefaultPortalOrigin(): string | null {
  const fromEnv = import.meta.env.VITE_DEFAULT_PORTAL_ORIGIN;
  if (fromEnv && String(fromEnv).trim()) {
    return String(fromEnv).trim().replace(/\/$/, "");
  }
  return null;
}

function currentReturnUrl(): string {
  try {
    if (window.location.href) return window.location.href;
  } catch {
    /* fallthrough */
  }
  return "/";
}

/** 从尘明带来的 query / referrer 写入 sessionStorage。 */
export function captureChenmingPortalFromArrival(): void {
  const fromQuery = readQueryPortalHost();
  if (fromQuery) {
    saveChenmingPortalHost(fromQuery);
    return;
  }
  if (readStoredPortalHost()) return;
  const fromReferrer = readReferrerPortalHost();
  if (fromReferrer) {
    saveChenmingPortalHost(fromReferrer);
  }
}

export function getChenmingPortalHost(): string | null {
  const stored = readStoredPortalHost();
  if (stored) return stored;
  const origin = resolveDefaultPortalOrigin();
  if (!origin) return null;
  try {
    return new URL(origin).hostname;
  } catch {
    return null;
  }
}

export function buildChenmingPortalLoginUrl(returnUrl?: string): string | null {
  const target = returnUrl || currentReturnUrl();
  const stored = readStoredPortalHost();
  if (stored) {
    return `${portalProtocol(stored)}//${stored}/?redirect=${encodeURIComponent(target)}`;
  }
  const origin = resolveDefaultPortalOrigin();
  if (!origin) return null;
  return `${origin.replace(/\/$/, "")}/?redirect=${encodeURIComponent(target)}`;
}

/** 主动退出：打开门户登录页并带上 logout，由门户清掉自己的登录态。 */
export function buildChenmingPortalLogoutUrl(): string | null {
  const stored = readStoredPortalHost();
  if (stored) {
    return `${portalProtocol(stored)}//${stored}/login?logout=1`;
  }
  const origin = resolveDefaultPortalOrigin();
  if (!origin) return null;
  return `${origin.replace(/\/$/, "")}/login?logout=1`;
}

/**
 * 1. 有 sessionStorage 门户 → 回该地址
 * 2. 没有 → VITE_DEFAULT_PORTAL_ORIGIN
 * 桌面壳不跳尘明，仍用 Octop /login。
 */
export function redirectToChenmingPortalIfKnown(): boolean {
  if (isDesktopShell()) return false;
  captureChenmingPortalFromArrival();
  const url = buildChenmingPortalLoginUrl();
  if (!url) return false;
  window.location.replace(url);
  return true;
}

/** 退出登录时让门户一起退出，并停在门户登录页。 */
export function redirectToChenmingPortalLogout(): boolean {
  if (isDesktopShell()) return false;
  captureChenmingPortalFromArrival();
  const url = buildChenmingPortalLogoutUrl();
  if (!url) return false;
  window.location.replace(url);
  return true;
}
