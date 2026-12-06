"use client";

import PaperRouteRedirector from "@/components/papers/PaperRouteRedirector";

export default function LegacySummaryRedirect() {
  return (
    <PaperRouteRedirector
      targetSegment="summary"
      pageName="4–5 Section Comprehension"
      emptyDescription="Pick a paper from your Paper Bank or upload a PDF to generate its 4–5 section comprehension document."
    />
  );
}