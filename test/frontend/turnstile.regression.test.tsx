import React from "react";
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { render, screen, act } from "@testing-library/react";
import TurnstileWidget, { type TurnstileWidgetHandle } from "@/components/auth/TurnstileWidget";

vi.mock("next/script", () => ({
  default: ({ onReady }: { onReady?: () => void }) => {
    React.useEffect(() => {
      onReady?.();
    }, [onReady]);
    return null;
  },
}));

describe("TurnstileWidget Regression", () => {
  const originalSiteKey = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY;

  beforeEach(() => {
    vi.clearAllMocks();
    delete window.turnstile;
  });

  afterEach(() => {
    if (originalSiteKey === undefined) {
      delete process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY;
    } else {
      process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY = originalSiteKey;
    }
    delete window.turnstile;
  });

  it("renders nothing when NEXT_PUBLIC_TURNSTILE_SITE_KEY is unset (local dev parity)", () => {
    delete process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY;
    const onToken = vi.fn();
    const { container } = render(<TurnstileWidget action="signup" onTokenChange={onToken} />);
    expect(container.firstChild).toBeNull();
  });

  it("mounts explicitly with action, delivers token, and resets widget ID via ref", () => {
    const onToken = vi.fn();
    let capturedCallback: ((token: string) => void) | null = null;
    const renderMock = vi.fn((_el: HTMLElement, opts: { callback: (token: string) => void }) => {
      capturedCallback = opts.callback;
      return "wid-signup-1";
    });
    const resetMock = vi.fn();
    const removeMock = vi.fn();
    window.turnstile = { render: renderMock, reset: resetMock, remove: removeMock };

    const ref = React.createRef<TurnstileWidgetHandle>();
    const { unmount } = render(
      <TurnstileWidget ref={ref} action="signup" siteKey="0x4AAAAAA_TEST_SITEKEY" onTokenChange={onToken} />
    );

    expect(screen.getByTestId("turnstile-container-signup")).toBeInTheDocument();
    expect(renderMock).toHaveBeenCalledTimes(1);
    expect(renderMock.mock.calls[0][1]).toMatchObject({
      sitekey: "0x4AAAAAA_TEST_SITEKEY",
      action: "signup",
    });

    act(() => {
      capturedCallback?.("cf-valid-token-123");
    });
    expect(onToken).toHaveBeenCalledWith("cf-valid-token-123");

    act(() => {
      ref.current?.reset();
    });
    expect(resetMock).toHaveBeenCalledWith("wid-signup-1");
    expect(onToken).toHaveBeenLastCalledWith("");

    unmount();
    expect(removeMock).toHaveBeenCalledWith("wid-signup-1");
  });
});
