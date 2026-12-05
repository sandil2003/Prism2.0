"use client";

import { useEffect } from "react";
import { useParams } from "next/navigation";
import { usePaperContext } from "@/lib/context/PaperContext";
import SummaryPage from "@/app/(main)/summary/page";

export default function PaperSummaryRoute() {
  const params = useParams();
  const { selectPaper, selectedPaperId } = usePaperContext();
  const id = params?.id as string;

  useEffect(() => {
    if (id && id !== selectedPaperId) {
      selectPaper(id);
    }
  }, [id, selectedPaperId, selectPaper]);

  return <SummaryPage />;
}
