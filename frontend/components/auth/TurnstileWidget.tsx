"use client";

import Script from "next/script";
import { forwardRef, useCallback, useEffect, useImperativeHandle, useRef, useState } from "react";

type TurnstileWidgetId = string;

interface TurnstileRenderOptions {
  sitekey: string;
  action?: string;
  theme?: "light" | "dark" | "auto";
  callback: (token: string) => void;
  "expired-callback"?: () => void;
  "error-callback"?: () => void;
}

interface TurnstileApi {
  render: (container: HTMLElement, options: TurnstileRenderOptions) => TurnstileWidgetId;
  reset: (widgetId?: TurnstileWidgetId) => void;
  remove?: (widgetId: TurnstileWidgetId) => void;
}

declare global {
  interface Window {
    turnstile?: TurnstileApi;
  }
}

export interface TurnstileWidgetHandle {
  reset: () => void;
}

interface TurnstileWidgetProps {
  action: "signup" | "login";
  onTokenChange: (token: string) => void;
  siteKey?: string;
}

/**
 * Reusable Cloudflare Turnstile widget using explicit rendering and per-surface widget IDs.
 * Renders nothing when NEXT_PUBLIC_TURNSTILE_SITE_KEY is unset so local development stays frictionless.
 */
const TurnstileWidget = forwardRef<TurnstileWidgetHandle, TurnstileWidgetProps>(
  function TurnstileWidget({ action, onTokenChange, siteKey }, ref) {
    const resolvedSiteKey = (siteKey ?? process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY ?? "").trim();
    const containerRef = useRef<HTMLDivElement | null>(null);
    const widgetIdRef = useRef<TurnstileWidgetId | null>(null);
    const onTokenChangeRef = useRef(onTokenChange);
    const [widgetError, setWidgetError] = useState<string | null>(null);

    useEffect(() => {
      onTokenChangeRef.current = onTokenChange;
    }, [onTokenChange]);

    const mountWidget = useCallback(() => {
      if (!resolvedSiteKey || !containerRef.current || widgetIdRef.current !== null) {
        return;
      }
      if (typeof window === "undefined" || !window.turnstile) {
        return;
      }
      setWidgetError(null);
      widgetIdRef.current = window.turnstile.render(containerRef.current, {
        sitekey: resolvedSiteKey,
        action,
        theme: "light",
        callback: (token: string) => {
          setWidgetError(null);
          onTokenChangeRef.current(token);
        },
        "expired-callback": () => {
          onTokenChangeRef.current("");
        },
        "error-callback": () => {
          onTokenChangeRef.current("");
          setWidgetError("Verification challenge failed to load. Please retry.");
        },
      });
    }, [action, resolvedSiteKey]);

    useEffect(() => {
      mountWidget();
      return () => {
        if (widgetIdRef.current !== null && typeof window !== "undefined") {
          try {
            window.turnstile?.remove?.(widgetIdRef.current);
          } catch {
            // Ignore cleanup errors if script was torn down
          }
          widgetIdRef.current = null;
        }
      };
    }, [mountWidget]);

    useImperativeHandle(
      ref,
      () => ({
        reset: () => {
          if (widgetIdRef.current !== null && typeof window !== "undefined") {
            try {
              window.turnstile?.reset(widgetIdRef.current);
            } catch {
              // Ignore reset errors if script is unavailable
            }
          }
          onTokenChangeRef.current("");
        },
      }),
      []
    );

    if (!resolvedSiteKey) {
      return null;
    }

    return (
      <div className="pt-1" data-testid={`turnstile-container-${action}`}>
        <Script
          src="https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit"
          strategy="afterInteractive"
          onReady={mountWidget}
        />
        <div ref={containerRef} className="min-h-[65px]" />
        {widgetError && (
          <p role="alert" className="text-[12px] text-[#931338] mt-1.5">
            {widgetError}
          </p>
        )}
      </div>
    );
  }
);

export default TurnstileWidget;
