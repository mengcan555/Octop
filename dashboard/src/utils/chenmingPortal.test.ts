import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import {
  CHENMING_PORTAL_HOST_KEY,
  buildChenmingPortalLoginUrl,
  buildChenmingPortalLogoutUrl,
  captureChenmingPortalFromArrival,
  normalizeChenmingPortalHost,
  resolveDefaultPortalOrigin,
  saveChenmingPortalHost,
} from "./chenmingPortal";

describe("chenmingPortal", () => {
  const replace = vi.fn();

  beforeEach(() => {
    sessionStorage.clear();
    replace.mockClear();
    Object.defineProperty(window, "location", {
      configurable: true,
      value: {
        hostname: "ai.chenmingedu.com",
        href: "https://ai.chenmingedu.com/chat",
        search: "",
        replace,
      },
    });
    Object.defineProperty(document, "referrer", {
      configurable: true,
      value: "",
    });
  });

  afterEach(() => {
    sessionStorage.clear();
    vi.unstubAllEnvs();
  });

  it("accepts regional and university portal hosts", () => {
    expect(normalizeChenmingPortalHost("bnufe.chenmingedu.com")).toBe(
      "bnufe.chenmingedu.com",
    );
    expect(normalizeChenmingPortalHost("https://qsa.chenmingedu.com/login")).toBe(
      "qsa.chenmingedu.com",
    );
    expect(normalizeChenmingPortalHost("qsa-dev.chenmingedu.com")).toBe(
      "qsa-dev.chenmingedu.com",
    );
  });

  it("rejects teacher / octop / other product hosts", () => {
    expect(normalizeChenmingPortalHost("teacher.chenmingedu.com")).toBeNull();
    expect(normalizeChenmingPortalHost("ai.chenmingedu.com")).toBeNull();
    expect(normalizeChenmingPortalHost("org.chenmingedu.com")).toBeNull();
    expect(normalizeChenmingPortalHost("example.com")).toBeNull();
  });

  it("captures portal_host from the query string", () => {
    Object.defineProperty(window, "location", {
      configurable: true,
      value: {
        hostname: "ai.chenmingedu.com",
        href: "https://ai.chenmingedu.com/?portal_host=bnufe.chenmingedu.com",
        search: "?portal_host=bnufe.chenmingedu.com",
        replace,
      },
    });
    captureChenmingPortalFromArrival();
    expect(sessionStorage.getItem(CHENMING_PORTAL_HOST_KEY)).toBe(
      "bnufe.chenmingedu.com",
    );
  });

  it("captures a chenming portal referrer", () => {
    Object.defineProperty(document, "referrer", {
      configurable: true,
      value: "https://bnufe.chenmingedu.com/login",
    });
    captureChenmingPortalFromArrival();
    expect(sessionStorage.getItem(CHENMING_PORTAL_HOST_KEY)).toBe(
      "bnufe.chenmingedu.com",
    );
  });

  it("builds https login url for prod hosts and http for -dev", () => {
    saveChenmingPortalHost("bnufe.chenmingedu.com");
    expect(buildChenmingPortalLoginUrl("https://ai.chenmingedu.com/chat")).toBe(
      "https://bnufe.chenmingedu.com/?redirect=" +
        encodeURIComponent("https://ai.chenmingedu.com/chat"),
    );
    saveChenmingPortalHost("qsa-dev.chenmingedu.com");
    expect(buildChenmingPortalLoginUrl("https://ai.chenmingedu.com/chat")).toContain(
      "http://qsa-dev.chenmingedu.com/?redirect=",
    );
  });

  it("builds a portal login url that also logs the portal out", () => {
    saveChenmingPortalHost("bnufe.chenmingedu.com");
    expect(buildChenmingPortalLogoutUrl()).toBe(
      "https://bnufe.chenmingedu.com/login?logout=1",
    );
    saveChenmingPortalHost("qsa-dev.chenmingedu.com");
    expect(buildChenmingPortalLogoutUrl()).toBe(
      "http://qsa-dev.chenmingedu.com/login?logout=1",
    );
  });

  it("uses VITE_DEFAULT_PORTAL_ORIGIN when sessionStorage is empty", () => {
    vi.stubEnv(
      "VITE_DEFAULT_PORTAL_ORIGIN",
      "https://qsa.chenmingedu.com",
    );
    expect(buildChenmingPortalLoginUrl("https://ai.chenmingedu.com/chat")).toBe(
      "https://qsa.chenmingedu.com/?redirect=" +
        encodeURIComponent("https://ai.chenmingedu.com/chat"),
    );
  });

  it("returns null when sessionStorage and VITE_DEFAULT_PORTAL_ORIGIN are empty", () => {
    vi.stubEnv("VITE_DEFAULT_PORTAL_ORIGIN", "");
    expect(resolveDefaultPortalOrigin()).toBeNull();
    expect(buildChenmingPortalLoginUrl("https://ai.chenmingedu.com/chat")).toBeNull();
  });
});
