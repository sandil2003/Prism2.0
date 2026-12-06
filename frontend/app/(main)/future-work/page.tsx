"use client";

import PaperRouteRedirector from "@/components/papers/PaperRouteRedirector";

export default function LegacyFutureWorkRedirect() {
  return (
    <PaperRouteRedirector
      targetSegment="future"
      pageName="Future Work & Gaps"
      emptyDescription="Select a paper from your Paper Bank to inspect limitations, open problems, and future research directions."
    />
  );
}