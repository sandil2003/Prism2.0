"use client";

import { useParams } from "next/navigation";
import ComprehensionReaderView from "@/components/papers/ComprehensionReaderView";

export default function PaperSummaryRoute() {
  const params = useParams();
  const id = String(params?.id || "");
  return <ComprehensionReaderView paperId={id} />;
}