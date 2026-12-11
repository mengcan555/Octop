import { beforeEach, describe, expect, it, vi } from "vitest";

vi.mock("./config", () => ({
  getApiUrl: (path: string) => `/api${path}`,
}));

vi.mock("../i18n", () => ({
  default: { language: "zh" },
}));

function unauthorizedResponse(): Response {
  return new Response("{}", {
    status: 401,
    headers: { "content-type": "application/json" },
  });
}

describe("401 handling", () => {
  const replace = vi.fn();
  let mod: typeof import("./request");

  beforeEach(async () => {
    vi.resetModules();
    vi.stubEnv("VITE_DEFAULT_PORTAL_ORIGIN", "");
    localStorage.clear();
    sessionStorage.clear();
    replace.mockClear();
    Object.defineProperty(window, "location", {
      configurable: true,
      value: {
        pathname: "/chat",
        hostname: "example.com",
        href: "https://example.com/chat",
        search: "",
        replace,
      },
    });
    vi.stubGlobal(
      "fetch",
      vi.fn(() => Promise.resolve(unauthorizedResponse())),
    );
    mod = await import("./request");
    mod.setAuthToken("expired-token");
  });

  it("lets an in-app listener take over the redirect instead of reloading", async () => {
    const listener = vi.fn((event: Event) => event.preventDefault());
    window.addEventListener(mod.UNAUTHORIZED_EVENT, listener);

    await expect(mod.request("/agents")).rejects.toThrow();

    expect(listener).toHaveBeenCalledOnce();
    expect(replace).not.toHaveBeenCalled();
    expect(mod.getAuthToken()).toBe("");

    window.removeEventListener(mod.UNAUTHORIZED_EVENT, listener);
  });

  it("stays on a read-only share link when a background request is unauthorized", async () => {
    Object.defineProperty(window, "location", {
      configurable: true,
      value: { pathname: "/share/abc", replace },
    });

    await expect(mod.request("/agents")).rejects.toThrow();

    expect(replace).not.toHaveBeenCalled();
  });

  it("falls back to a full-page navigation when nothing handles the event", async () => {
    await expect(mod.request("/agents")).rejects.toThrow();

    expect(replace).toHaveBeenCalledWith("/login");
  });

  it("falls back to VITE_DEFAULT_PORTAL_ORIGIN when the portal cache is empty", async () => {
    vi.stubEnv(
      "VITE_DEFAULT_PORTAL_ORIGIN",
      "https://qsa.chenmingedu.com",
    );
    Object.defineProperty(window, "location", {
      configurable: true,
      value: {
        pathname: "/chat",
        hostname: "ai.chenmingedu.com",
        href: "https://ai.chenmingedu.com/chat",
        search: "",
        replace,
      },
    });

    await expect(mod.request("/agents")).rejects.toThrow();

    expect(replace).toHaveBeenCalledWith(
      "https://qsa.chenmingedu.com/?redirect=" +
        encodeURIComponent("https://ai.chenmingedu.com/chat"),
    );
  });

  it("returns to the stored Chenming portal when the session expires", async () => {
    sessionStorage.setItem("chenming_portal_host", "bnufe.chenmingedu.com");
    Object.defineProperty(window, "location", {
      configurable: true,
      value: {
        pathname: "/chat",
        hostname: "ai.chenmingedu.com",
        href: "https://ai.chenmingedu.com/chat",
        search: "",
        replace,
      },
    });

    await expect(mod.request("/agents")).rejects.toThrow();

    expect(replace).toHaveBeenCalledWith(
      "https://bnufe.chenmingedu.com/?redirect=" +
        encodeURIComponent("https://ai.chenmingedu.com/chat"),
    );
  });

  it("clears the session when the server reports missing credentials", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve(
          new Response(
            JSON.stringify({
              error: {
                code: "MISSING_CREDENTIALS",
                message: "需要登录。",
                details: {},
              },
            }),
            {
              status: 401,
              headers: { "content-type": "application/json" },
            },
          ),
        ),
      ),
    );

    await expect(mod.request("/agents")).rejects.toThrow();

    expect(replace).toHaveBeenCalledWith("/login");
    expect(mod.getAuthToken()).toBe("");
  });

  it("keeps the local session when a 401 is a peer credential error", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve(
          new Response(
            JSON.stringify({
              error: {
                code: "BRIDGE_AUTH_FAILED",
                message: "peer rejected credentials",
                details: {},
              },
            }),
            {
              status: 401,
              headers: { "content-type": "application/json" },
            },
          ),
        ),
      ),
    );

    await expect(
      mod.request("/bridge/probe", { method: "POST" }),
    ).rejects.toMatchObject({
      message: "peer rejected credentials",
      apiError: { code: "BRIDGE_AUTH_FAILED" },
    });

    expect(replace).not.toHaveBeenCalled();
    expect(mod.getAuthToken()).toBe("expired-token");
  });

  it("redirects only once when several requests fail concurrently", async () => {
    const listener = vi.fn((event: Event) => event.preventDefault());
    window.addEventListener(mod.UNAUTHORIZED_EVENT, listener);

    await Promise.allSettled([
      mod.request("/agents"),
      mod.request("/skills"),
      mod.request("/cron"),
    ]);

    expect(listener).toHaveBeenCalledOnce();

    window.removeEventListener(mod.UNAUTHORIZED_EVENT, listener);
  });
});
