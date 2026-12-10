"use client";

import PaperRouteRedirector from "@/components/papers/PaperRouteRedirector";

export default function LegacyCitationMapRedirect() {
  return (
    <PaperRouteRedirector
      targetSegment="citations"
      pageName="Citation Map"
      emptyDescription="Select a paper from your Paper Bank to inspect its references, citation context, and lineage network."
    />
  );
}