import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import PwaInstallPrompt, { PwaAutoPrompt } from "./index";

type BridgeHost = Window & { octopDesktop?: unknown };

function installMemoryStorage() {
  const store = new Map<string, string>();
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    value: {
      getItem: (key: string) => store.get(key) ?? null,
      setItem: (key: string, value: string) => {
        store.set(key, value);
      },
      removeItem: (key: string) => {
        store.delete(key);
      },
      clear: () => {
        store.clear();
      },
    },
  });
}

describe("PwaInstallPrompt in desktop shell", () => {
  beforeEach(() => {
    installMemoryStorage();
  });

  afterEach(() => {
    delete (window as BridgeHost).octopDesktop;
  });

  it("hides the install button when the preload bridge is present", () => {
    Object.defineProperty(window, "octopDesktop", {
      configurable: true,
      value: {},
    });
    render(<PwaInstallPrompt appearance="chatFloat" />);
    expect(screen.queryByLabelText("安装应用")).toBeNull();
  });

  it("still offers install in a regular browser", () => {
    render(<PwaInstallPrompt appearance="chatFloat" />);
    expect(screen.getByLabelText("安装应用")).toBeInTheDocument();
  });
});

describe("Pwa install prompts on iPhone and iPad", () => {
  const originalUa = navigator.userAgent;
  const originalPlatform = navigator.platform;

  beforeEach(() => {
    installMemoryStorage();
  });

  afterEach(() => {
    Object.defineProperty(navigator, "userAgent", {
      configurable: true,
      value: originalUa,
    });
    Object.defineProperty(navigator, "platform", {
      configurable: true,
      value: originalPlatform,
    });
    Object.defineProperty(navigator, "maxTouchPoints", {
      configurable: true,
      value: 0,
    });
  });

  it("hides the install button and the auto guide on iPhone", () => {
    Object.defineProperty(navigator, "userAgent", {
      configurable: true,
      value:
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15",
    });
    render(
      <>
        <PwaInstallPrompt appearance="chatFloat" />
        <PwaAutoPrompt />
      </>,
    );
    expect(screen.queryByLabelText("安装应用")).toBeNull();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("hides the install button on Android", () => {
    Object.defineProperty(navigator, "userAgent", {
      configurable: true,
      value:
        "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    });
    render(<PwaInstallPrompt appearance="chatFloat" />);
    expect(screen.queryByLabelText("安装应用")).toBeNull();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  it("hides the install button on iPadOS desktop-class Safari", () => {
    Object.defineProperty(navigator, "userAgent", {
      configurable: true,
      value:
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15",
    });
    Object.defineProperty(navigator, "platform", {
      configurable: true,
      value: "MacIntel",
    });
    Object.defineProperty(navigator, "maxTouchPoints", {
      configurable: true,
      value: 5,
    });
    render(<PwaInstallPrompt appearance="chatFloat" />);
    expect(screen.queryByLabelText("安装应用")).toBeNull();
  });
});
