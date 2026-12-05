"use client";

import { useEffect, useRef, useState, useCallback, useMemo } from "react";
import { ScrollProgressService } from "./scroll-controller";
import { ResearchCharacteristic, ScrollProgressState } from "./types";
import { RESEARCH_CHARACTERISTICS } from "./constants";

export interface UseScrollProgressReturn {
  readonly state: ScrollProgressState;
  readonly characteristics: readonly ResearchCharacteristic[];
  readonly activeCharacteristic: ResearchCharacteristic;
  readonly jumpToStage: (stageIndex: number) => void;
}

const NAVBAR_OFFSET_PX = 64;

export function useScrollProgress(
  containerRef: React.RefObject<HTMLElement | null>
): UseScrollProgressReturn {
  const service = useMemo(() => new ScrollProgressService(RESEARCH_CHARACTERISTICS), []);
  const [state, setState] = useState<ScrollProgressState>(() => service.calculateState(0));
  const rafIdRef = useRef<number | null>(null);

  const updateProgress = useCallback(() => {
    if (!containerRef.current) return;

    const rect = containerRef.current.getBoundingClientRect();
    const viewportHeight = Math.max(1, window.innerHeight - NAVBAR_OFFSET_PX);
    const scrollY = window.scrollY || window.pageYOffset;

    const newState = service.update(scrollY, rect.top - NAVBAR_OFFSET_PX, rect.height, viewportHeight);

    setState((prev) => {
      // Avoid re-renders if state hasn't meaningfully changed
      if (
        Math.abs(prev.progress - newState.progress) < 0.001 &&
        prev.activeStageIndex === newState.activeStageIndex &&
        prev.isStickyActive === newState.isStickyActive
      ) {
        return prev;
      }
      return newState;
    });
  }, [containerRef, service]);

  useEffect(() => {
    // Check prefers-reduced-motion
    const mediaQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    service.setReducedMotion(mediaQuery.matches);

    const handleMediaChange = (e: MediaQueryListEvent) => {
      service.setReducedMotion(e.matches);
      updateProgress();
    };
    mediaQuery.addEventListener("change", handleMediaChange);

    const handleScrollOrResize = () => {
      if (rafIdRef.current !== null) return;
      rafIdRef.current = window.requestAnimationFrame(() => {
        updateProgress();
        rafIdRef.current = null;
      });
    };

    window.addEventListener("scroll", handleScrollOrResize, { passive: true });
    window.addEventListener("resize", handleScrollOrResize, { passive: true });

    // Initial update scheduled on next tick
    const timer = window.setTimeout(updateProgress, 10);

    return () => {
      window.clearTimeout(timer);
      mediaQuery.removeEventListener("change", handleMediaChange);
      window.removeEventListener("scroll", handleScrollOrResize);
      window.removeEventListener("resize", handleScrollOrResize);
      if (rafIdRef.current !== null) {
        window.cancelAnimationFrame(rafIdRef.current);
      }
    };
  }, [service, updateProgress]);

  const jumpToStage = useCallback(
    (stageIndex: number) => {
      if (!containerRef.current) return;
      const rect = containerRef.current.getBoundingClientRect();
      const currentScrollY = window.scrollY || window.pageYOffset;
      const containerTop = currentScrollY + rect.top - NAVBAR_OFFSET_PX;
      const viewportHeight = Math.max(1, window.innerHeight - NAVBAR_OFFSET_PX);
      const scrollableDistance = Math.max(1, rect.height - viewportHeight);
      const stageSpan = 1 / RESEARCH_CHARACTERISTICS.length;
      const targetProgress = stageIndex * stageSpan + stageSpan * 0.35;
      const targetScrollY = containerTop + targetProgress * scrollableDistance;

      window.scrollTo({
        top: targetScrollY,
        behavior: "smooth",
      });
    },
    [containerRef]
  );

  const activeCharacteristic =
    RESEARCH_CHARACTERISTICS[state.activeStageIndex] || RESEARCH_CHARACTERISTICS[0];

  return {
    state,
    characteristics: RESEARCH_CHARACTERISTICS,
    activeCharacteristic,
    jumpToStage,
  };
}
