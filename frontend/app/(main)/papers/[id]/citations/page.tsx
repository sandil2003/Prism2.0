"use client";

import { useParams } from "next/navigation";
import CitationMapView from "@/components/papers/CitationMapView";

export default function PaperCitationsRoute() {
  const params = useParams();
  const id = String(params?.id || "");
  return <CitationMapView paperId={id} />;
}