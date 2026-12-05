"use client";

import { useEffect } from "react";
import { useParams } from "next/navigation";
import { usePaperContext } from "@/lib/context/PaperContext";
import CitationMapPage from "@/app/(main)/citation-map/page";

export default function PaperCitationsRoute() {
  const params = useParams();
  const { selectPaper, selectedPaperId } = usePaperContext();
  const id = params?.id as string;

  useEffect(() => {
    if (id && id !== selectedPaperId) {
      selectPaper(id);
    }
  }, [id, selectedPaperId, selectPaper]);

  return <CitationMapPage />;
}
