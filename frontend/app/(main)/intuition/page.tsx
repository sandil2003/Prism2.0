"use client";

import PaperRouteRedirector from "@/components/papers/PaperRouteRedirector";

export default function LegacyIntuitionRedirect() {
  return (
    <PaperRouteRedirector
      targetSegment="intuition"
      pageName="Mathematical Intuition"
      emptyDescription="Select a paper from your Paper Bank to inspect its equations, symbol definitions, and interactive visual models."
    />
  );
}