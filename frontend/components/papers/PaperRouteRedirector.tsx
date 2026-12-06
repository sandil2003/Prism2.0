"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { usePaperContext } from "@/lib/context/PaperContext";
import EmptyPaperState from "@/components/ui/EmptyPaperState";

interface PaperRouteRedirectorProps {
  targetSegment: "summary" | "intuition" | "citations" | "future";
  pageName: string;
  emptyDescription: string;
}

export default function PaperRouteRedirector({
  targetSegment,
  pageName,
  emptyDescription,
}: PaperRouteRedirectorProps) {
  const router = useRouter();
  const { selectedPaperId, papers, isLoading } = usePaperContext();
  const targetPaperId = selectedPaperId || papers[0]?.id || null;

  useEffect(() => {
    if (!isLoading && targetPaperId) {
      router.replace(`/papers/${targetPaperId}/${targetSegment}`);
    }
  }, [isLoading, targetPaperId, targetSegment, router]);

  if (isLoading || targetPaperId) {
    return (
      <div className="max-w-5xl mx-auto px-6 sm:px-10 py-14 text-[15px] text-[#4A5468]">
        Opening {pageName}...
      </div>
    );
  }

  return <EmptyPaperState pageName={pageName} description={emptyDescription} />;
}