"use client";

import { useParams } from "next/navigation";
import FutureWorkView from "@/components/papers/FutureWorkView";

export default function PaperFutureRoute() {
  const params = useParams();
  const id = String(params?.id || "");
  return <FutureWorkView paperId={id} />;
}