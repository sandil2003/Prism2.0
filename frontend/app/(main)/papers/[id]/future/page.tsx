"use client";

import { useEffect } from "react";
import { useParams } from "next/navigation";
import { usePaperContext } from "@/lib/context/PaperContext";
import FutureWorkPage from "@/app/(main)/future-work/page";

export default function PaperFutureRoute() {
  const params = useParams();
  const { selectPaper, selectedPaperId } = usePaperContext();
  const id = params?.id as string;

  useEffect(() => {
    if (id && id !== selectedPaperId) {
      selectPaper(id);
    }
  }, [id, selectedPaperId, selectPaper]);

  return <FutureWorkPage />;
}
