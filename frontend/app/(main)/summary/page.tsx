"use client";

import PaperRouteRedirector from "@/components/papers/PaperRouteRedirector";

export default function LegacySummaryRedirect() {
  return (
    <PaperRouteRedirector
      targetSegment="summary"
      pageName="Summary"
      emptyDescription="Pick a paper from your Paper Bank or upload a PDF to generate its Summary."
    />
  );
}