"use client";

import { useParams } from "next/navigation";
import MathIntuitionView from "@/components/papers/MathIntuitionView";

export default function PaperIntuitionRoute() {
  const params = useParams();
  const id = String(params?.id || "");
  return <MathIntuitionView paperId={id} />;
}