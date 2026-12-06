"use client";

import { useEffect, useState } from "react";
import { resultsApi, type FigureItem } from "@/lib/api";

interface PaperFigureCardProps {
  paperId: string;
  figureId: string;
  figure?: FigureItem;
}

/**
 * Renders an extracted Docling paper figure inline using an authenticated blob fetch,
 * falling back cleanly to caption-only metadata if the image file is unavailable.
 */
export default function PaperFigureCard({ paperId, figureId, figure }: PaperFigureCardProps) {
  const [objectUrl, setObjectUrl] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const lookupKey = figure?.id || figureId;
  const hasImagePath = Boolean(figure?.image_path);

  useEffect(() => {
    if (!hasImagePath) return;
    const controller = new AbortController();
    let createdUrl: string | null = null;

    resultsApi
      .fetchFigureBlob(paperId, lookupKey, controller.signal)
      .then((blob) => {
        if (controller.signal.aborted) return;
        createdUrl = URL.createObjectURL(blob);
        setObjectUrl(createdUrl);
        setFailed(false);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });

    return () => {
      controller.abort();
      if (createdUrl) {
        URL.revokeObjectURL(createdUrl);
      }
    };
  }, [paperId, lookupKey, hasImagePath]);

  return (
    <figure className="overflow-hidden rounded-2xl border border-[#B6E2EF] bg-[#ECF8FC]/60 flex flex-col">
      {objectUrl && !failed && (
        <div className="bg-white border-b border-[#B6E2EF]/70 p-3 flex items-center justify-center">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={objectUrl}
            alt={figure?.caption || figureId}
            loading="lazy"
            className="max-h-72 w-auto max-w-full rounded-xl object-contain"
          />
        </div>
      )}
      <figcaption className="p-4">
        <div className="flex items-center justify-between gap-2 mb-1">
          <p className="text-[13px] font-bold text-[#14667D]">{figureId}</p>
          {figure?.page_number ? (
            <span className="text-[11px] font-mono text-[#6E788C]">p. {figure.page_number}</span>
          ) : null}
        </div>
        <p className="text-[13px] text-[#4A5468] leading-relaxed">
          {figure?.caption || "Referenced figure extracted from paper"}
        </p>
      </figcaption>
    </figure>
  );
}