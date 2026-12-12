"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSWRConfig } from "swr";
import { ApiError, paperApi } from "@/lib/api";
import { SWR_KEYS, usePaper, usePaperCitations } from "@/lib/api/hooks";
import type { CitationItem } from "@/lib/api/types";
import { usePaperContext } from "@/lib/context/PaperContext";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import EmptyPaperState from "@/components/ui/EmptyPaperState";
import PrismIcon from "@/components/ui/PrismIcon";

export const CITATION_MAP_COMING_SOON = true;

interface CitationMapViewProps {
  paperId: string;
  forceEnabled?: boolean;
}

interface ConstellationNode {
  citation: CitationItem;
  index: number;
  ring: number;
  radius: number;
  x: number;
  y: number;
}

interface ConstellationLayout {
  nodes: ConstellationNode[];
  rings: number[];
  ringRadii: number[];
  halfSpan: number;
}

function computeConstellationLayout(items: CitationItem[]): ConstellationLayout {
  const nodes: ConstellationNode[] = [];
  const ringRadii: number[] = [];
  let cursor = 0;
  let ring = 0;

  while (cursor < items.length) {
    const capacity = 10 + ring * 8;
    const count = Math.min(capacity, items.length - cursor);
    const radius = 130 + ring * 92;
    const angleOffset = ring % 2 === 1 ? Math.PI / count : 0;
    ringRadii.push(radius);

    for (let slot = 0; slot < count; slot++) {
      const idx = cursor + slot;
      const angle = (slot / count) * 2 * Math.PI - Math.PI / 2 + angleOffset;
      nodes.push({
        citation: items[idx],
        index: idx,
        ring,
        radius,
        x: radius * Math.cos(angle),
        y: radius * Math.sin(angle),
      });
    }

    cursor += count;
    ring += 1;
  }

  const maxRadius = ringRadii.length > 0 ? ringRadii[ringRadii.length - 1] : 130;
  const halfSpan = Math.max(240, maxRadius + 68);
  const rings = ringRadii.map((_, idx) => idx);

  return { nodes, rings, ringRadii, halfSpan };
}

export default function CitationMapView({ paperId, forceEnabled = false }: CitationMapViewProps) {
  const { mutate } = useSWRConfig();
  const { papers, selectedPaperId, selectPaper } = usePaperContext();
  const cachedPaper = useMemo(() => papers.find((p) => p.id === paperId) ?? null, [papers, paperId]);
  const { data: paper, isLoading: paperLoading } = usePaper(paperId, cachedPaper);
  const { data: fetchedCitations, isLoading: citationsLoading } = usePaperCitations(paperId);

  const citations = useMemo(() => fetchedCitations ?? [], [fetchedCitations]);
  const [viewMode, setViewMode] = useState<"list" | "network">("list");
  const [selectedCitationId, setSelectedCitationId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [activeRing, setActiveRing] = useState<number | "all">("all");
  const [zoom, setZoom] = useState(1);
  const [reextracting, setReextracting] = useState(false);
  const [reextractError, setReextractError] = useState<string | null>(null);

  useEffect(() => {
    if (paperId && paperId !== selectedPaperId) {
      selectPaper(paperId);
    }
  }, [paperId, selectedPaperId, selectPaper]);

  const filteredCitations = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return citations;
    return citations.filter(
      (c) =>
        c.title.toLowerCase().includes(q) ||
        (c.citation_key && c.citation_key.toLowerCase().includes(q)) ||
        (c.year && String(c.year).includes(q)) ||
        (c.authors && c.authors.some((a) => a.toLowerCase().includes(q))) ||
        (c.venue && c.venue.toLowerCase().includes(q)) ||
        (c.raw_reference && c.raw_reference.toLowerCase().includes(q)) ||
        (c.citation_context && c.citation_context.toLowerCase().includes(q))
    );
  }, [citations, searchQuery]);

  const constellation = useMemo(() => computeConstellationLayout(filteredCitations), [filteredCitations]);

  const effectiveRing: number | "all" =
    activeRing !== "all" && !constellation.rings.includes(activeRing) ? "all" : activeRing;

  const visibleNodes = useMemo(() => {
    if (effectiveRing === "all") return constellation.nodes;
    return constellation.nodes.filter((n) => n.ring === effectiveRing);
  }, [constellation.nodes, effectiveRing]);

  const visibleHalfSpan = useMemo(() => {
    if (effectiveRing === "all") return constellation.halfSpan;
    const focusedRadius = constellation.ringRadii[effectiveRing] ?? 130;
    return Math.max(220, focusedRadius + 68);
  }, [constellation.halfSpan, constellation.ringRadii, effectiveRing]);

  const handleReextract = async () => {
    if (!paperId || reextracting) return;
    setReextracting(true);
    setReextractError(null);
    try {
      const updated = await paperApi.reextractCitations(paperId);
      await mutate(SWR_KEYS.citations(paperId), updated, false);
      setActiveRing("all");
      setSelectedCitationId(updated[0]?.id ?? null);
    } catch (err) {
      if (err instanceof ApiError) {
        setReextractError(err.message);
      } else if (err instanceof Error) {
        setReextractError(err.message);
      } else {
        setReextractError("Unable to re-extract references from this paper.");
      }
    } finally {
      setReextracting(false);
    }
  };

  if (CITATION_MAP_COMING_SOON && !forceEnabled) {
    const summaryHref = paperId ? `/papers/${paperId}/summary` : "/summary";
    const futureHref = paperId ? `/papers/${paperId}/future` : "/future-work";

    return (
      <div
        data-testid="citation-map-coming-soon"
        className="max-w-6xl mx-auto px-6 sm:px-10 py-10 md:py-12 font-sans space-y-7"
      >
        <header>
          <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#ECF8FC] border border-[#B6E2EF] text-[13px] font-semibold text-[#14667D]">
                <span className="w-2 h-2 rounded-full bg-[#248FAD]" />
                <span>Cerulean Facet · Citation Lineage</span>
              </div>
              <span className="inline-flex items-center px-3 py-1 rounded-full bg-[#ECF8FC] border border-[#B6E2EF] text-[#14667D] text-[11px] font-semibold uppercase tracking-wide">
                Coming Soon
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2.5">
              <Link
                href={summaryHref}
                className="btn-prism-ghost min-h-[40px] text-[13px] px-4 py-2 inline-flex items-center gap-1.5"
              >
                <PrismIcon name="arrow_back" size={16} />
                <span>Back to Summary</span>
              </Link>
              <Link
                href={futureHref}
                className="btn-prism-ghost min-h-[40px] text-[13px] px-4 py-2 inline-flex items-center gap-1.5"
              >
                <span>Explore Future Work</span>
                <PrismIcon name="arrow_forward" size={16} />
              </Link>
            </div>
          </div>

          <h1 className="font-editorial text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15] mb-2.5">
            Citation Lineage &amp; References
          </h1>
          <p className="text-[15px] text-[#4A5468] max-w-2xl leading-relaxed">
            This feature is currently frozen while we upgrade bibliography parsing and reference enrichment for full accuracy across all academic citation styles.
          </p>
        </header>

        <div
          aria-hidden="true"
          className="pointer-events-none select-none opacity-45 space-y-4"
        >
          <div className="bg-white border border-[#E8E6DF] rounded-[24px] p-5 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="px-4 py-2 rounded-full bg-[#248FAD] text-white text-[13px] font-semibold">
                References List
              </span>
              <span className="px-4 py-2 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[#4A5468] text-[13px] font-semibold">
                Lineage Constellation
              </span>
            </div>
            <span className="px-3.5 py-1.5 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[13px] text-[#6E788C]">
              Search citations...
            </span>
          </div>

          <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-10 text-center space-y-3">
            <div className="w-12 h-12 mx-auto rounded-2xl bg-[#ECF8FC] border border-[#B6E2EF] flex items-center justify-center text-[#248FAD]">
              <PrismIcon name="account_tree" size={22} />
            </div>
            <p className="font-editorial text-xl font-semibold text-[#161B26]">
              Citation Map — Coming Soon
            </p>
            <p className="text-[14px] text-[#4A5468] max-w-md mx-auto">
              Full reference extraction, interactive lineage constellations, and in-paper citation context will return shortly.
            </p>
          </div>
        </div>
      </div>
    );
  }

  if (paperLoading && !paper) {
    return (
      <div className="max-w-6xl mx-auto px-6 sm:px-10 py-12 text-[15px] text-[#4A5468]">
        Loading citation map...
      </div>
    );
  }

  if (!paper) {
    return (
      <EmptyPaperState
        pageName="Citation Map"
        description="Select a paper from your Paper Bank to inspect its references, citation context, and lineage network."
      />
    );
  }

  const activeCitation =
    filteredCitations.find((c) => c.id === selectedCitationId) ||
    filteredCitations[0] ||
    citations[0];

  const isFiltered = searchQuery.trim().length > 0;

  return (
    <div className="max-w-6xl mx-auto px-6 sm:px-10 py-10 md:py-12 font-sans space-y-7">
      <header>
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#ECF8FC] border border-[#B6E2EF] text-[13px] font-semibold text-[#14667D]">
            <span className="w-2 h-2 rounded-full bg-[#248FAD]" />
            <span>
              Cerulean Facet · {paper.venue || "Academic Paper"} · {paper.publication_year || "Paper"}
            </span>
          </div>

          <Link
            href={`/papers/${paper.id}/future`}
            className="btn-prism-ghost min-h-[40px] text-[13px] px-4 py-2 inline-flex items-center gap-1.5"
          >
            <span>Explore Future Work</span>
            <PrismIcon name="arrow_forward" size={16} />
          </Link>
        </div>

        <h1 className="font-editorial text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15] mb-2.5">
          Citation Lineage &amp; References
        </h1>
        <p className="text-[15px] text-[#4A5468] max-w-3xl leading-relaxed">
          Extracted references and in-paper citation context for{" "}
          <strong className="text-[#161B26] font-semibold">{paper.title}</strong>.
        </p>
      </header>

      <div className="bg-white border border-[#E8E6DF] rounded-[24px] p-4 md:p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="inline-flex items-center bg-[#FAF9F6] border border-[#E8E6DF] p-1.5 rounded-full self-start">
          <button
            type="button"
            onClick={() => setViewMode("list")}
            className={`min-h-[38px] flex items-center gap-2 px-4 py-1.5 rounded-full text-[13px] font-semibold transition-colors cursor-pointer ${
              viewMode === "list" ? "bg-[#248FAD] text-white" : "text-[#4A5468] hover:text-[#161B26]"
            }`}
          >
            <PrismIcon name="format_list_numbered" size={18} />
            <span>References List</span>
          </button>

          <button
            type="button"
            onClick={() => setViewMode("network")}
            className={`min-h-[38px] flex items-center gap-2 px-4 py-1.5 rounded-full text-[13px] font-semibold transition-colors cursor-pointer ${
              viewMode === "network"
                ? "bg-[#248FAD] text-white"
                : "text-[#4A5468] hover:text-[#161B26]"
            }`}
          >
            <PrismIcon name="account_tree" size={18} />
            <span>Lineage Constellation</span>
          </button>
        </div>

        <div className="flex items-center gap-3.5">
          <span className="text-[13px] text-[#4A5468] font-mono hidden md:inline">
            {searchQuery.trim() ? `${filteredCitations.length} of ${citations.length}` : citations.length} references
          </span>

          <button
            type="button"
            onClick={handleReextract}
            disabled={reextracting}
            data-testid="reextract-citations-btn"
            className="btn-prism-ghost min-h-[40px] px-3.5 py-2 text-[13px] inline-flex items-center gap-1.5 disabled:opacity-60 cursor-pointer"
          >
            <PrismIcon
              name="refresh"
              size={15}
              className={reextracting ? "animate-spin" : ""}
            />
            <span>{reextracting ? "Re-extracting..." : "Re-extract References"}</span>
          </button>

          <div className="relative w-full sm:w-64">
            <PrismIcon
              name="search"
              size={18}
              className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#6E788C]"
            />
            <input
              data-testid="citation-search-input"
              aria-label="Search citations"
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search citations..."
              className="w-full min-h-[42px] pl-10 pr-9 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-full text-[14px] text-[#161B26] placeholder:text-[#6E788C] focus:bg-white focus:outline-none focus:border-[#248FAD]"
            />
            {searchQuery && (
              <button
                data-testid="citation-search-clear"
                type="button"
                onClick={() => setSearchQuery("")}
                aria-label="Clear citation search"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded-full text-[#6E788C] hover:text-[#161B26] hover:bg-white cursor-pointer"
              >
                <PrismIcon name="close" size={15} />
              </button>
            )}
          </div>
        </div>
      </div>

      {reextractError && (
        <div className="bg-[#FDF1F4] border border-[#F5C2CF] text-[#9B163B] rounded-2xl px-4 py-3 text-[14px] flex items-center gap-2.5">
          <PrismIcon name="error" size={18} />
          <span>{reextractError}</span>
        </div>
      )}

      {citationsLoading && !fetchedCitations ? (
        <div className="space-y-4 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 bg-white border border-[#E8E6DF] rounded-[24px]" />
          ))}
        </div>
      ) : citations.length === 0 ? (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center space-y-4">
          <h3 className="font-editorial text-xl font-semibold text-[#161B26]">
            No citations extracted
          </h3>
          <p className="text-[14px] text-[#4A5468]">
            This paper did not have a standard references section detected yet.
          </p>
          <button
            type="button"
            onClick={handleReextract}
            disabled={reextracting}
            className="btn-prism min-h-[42px] px-5 py-2 text-[14px] inline-flex items-center gap-2 cursor-pointer disabled:opacity-60"
          >
            <PrismIcon name="refresh" size={16} className={reextracting ? "animate-spin" : ""} />
            <span>{reextracting ? "Re-extracting..." : "Re-extract References"}</span>
          </button>
        </div>
      ) : filteredCitations.length === 0 ? (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center">
          <h3 className="font-editorial text-xl font-semibold text-[#161B26]">
            No matching citations
          </h3>
          <p className="text-[14px] text-[#4A5468] mt-1.5">
            Try clearing or adjusting your search query across {citations.length} extracted references.
          </p>
        </div>
      ) : viewMode === "list" ? (
        filteredCitations.length === 0 ? (
          <div
            data-testid="citation-empty-search"
            className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center"
          >
            <h3 className="font-editorial text-xl font-semibold text-[#161B26]">
              No matching citations
            </h3>
            <p className="text-[14px] text-[#4A5468] mt-1.5 mb-5">
              No references matched &ldquo;{searchQuery}&rdquo;.
            </p>
            <button
              type="button"
              onClick={() => setSearchQuery("")}
              className="btn-prism-ghost min-h-[40px] px-5 py-2 text-[13px] cursor-pointer"
            >
              Clear search
            </button>
          </div>
        ) : (
        <div className="space-y-4">
          {filteredCitations.map((cit, idx) => {
            const facet = prismSpectrum.getFacetByIndex(idx);
            const hasMetaLine = (cit.authors && cit.authors.length > 0) || cit.year || cit.venue;
            return (
              <div
                key={cit.id}
                className="bg-white border border-[#E8E6DF] rounded-[24px] p-6 md:p-7 hover:border-[#B6E2EF] transition-colors"
              >
                <div className="flex items-start gap-4">
                  <div
                    className="font-mono text-[13px] font-bold px-3 py-1.5 rounded-xl shrink-0 border"
                    style={{
                      backgroundColor: facet.softWash,
                      borderColor: facet.borderTint,
                      color: facet.textOnSoft,
                    }}
                  >
                    {cit.citation_key || `[${idx + 1}]`}
                  </div>

                  <div className="flex-1 min-w-0">
                    <h3 className="font-editorial text-xl font-semibold text-[#161B26] leading-snug mb-1.5">
                      {cit.title}
                    </h3>

                    {hasMetaLine && (
                      <div className="flex flex-wrap items-center gap-2 text-[14px] text-[#4A5468] mb-3.5">
                        {cit.authors && cit.authors.length > 0 && (
                          <span>{cit.authors.join(", ")}</span>
                        )}
                        {cit.year && (
                          <span className="font-mono text-[#161B26]">
                            {cit.authors && cit.authors.length > 0 ? `· ${cit.year}` : cit.year}
                          </span>
                        )}
                        {cit.venue && <span>· {cit.venue}</span>}
                      </div>
                    )}

                    {cit.raw_reference && (
                      <p className="text-[13px] text-[#5C667A] leading-relaxed mb-3.5">
                        {cit.raw_reference}
                      </p>
                    )}

                    {cit.citation_context && (
                      <div className="bg-[#ECF8FC]/65 border-l-3 border-[#248FAD] p-4 rounded-r-2xl mb-4">
                        <span className="text-[12px] font-semibold text-[#14667D] block mb-1">
                          In-Paper Context
                        </span>
                        <p className="text-[14px] text-[#161B26] leading-relaxed">
                          {cit.citation_context}
                        </p>
                      </div>
                    )}

                    {(cit.doi || cit.url) && (
                      <div className="flex flex-wrap items-center gap-5 text-[13px] pt-3 border-t border-[#E8E6DF] font-mono">
                        {cit.doi && (
                          <a
                            href={cit.doi.startsWith("http") ? cit.doi : `https://doi.org/${cit.doi}`}
                            target="_blank"
                            rel="noreferrer"
                            className="text-[#14667D] hover:underline flex items-center gap-1.5 font-semibold"
                          >
                            <PrismIcon name="link" size={16} />
                            <span>DOI: {cit.doi.replace("https://doi.org/", "")}</span>
                          </a>
                        )}
                        {cit.url && (
                          <a
                            href={cit.url}
                            target="_blank"
                            rel="noreferrer"
                            className="text-[#161B26] hover:underline flex items-center gap-1.5 font-semibold"
                          >
                            <PrismIcon name="open_in_new" size={16} />
                            <span>Source</span>
                          </a>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
        )
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 bg-white border border-[#E8E6DF] rounded-[28px] p-6 md:p-7 flex flex-col justify-between overflow-hidden gap-4">
            <div className="flex flex-wrap justify-between items-center gap-3 text-[14px]">
              <div className="flex items-center gap-2.5">
                <span className="font-semibold text-[#161B26]">Click any node to inspect</span>
                <span className="text-[#4A5468] font-mono text-[12px]">
                  ({visibleNodes.length} shown)
                </span>
              </div>

              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setZoom((z) => Math.max(0.6, Number((z - 0.2).toFixed(1))))}
                  aria-label="Zoom out constellation"
                  className="px-2.5 py-1 rounded-lg border border-[#E8E6DF] bg-[#FAF9F6] text-[12px] font-mono text-[#161B26] hover:border-[#248FAD] cursor-pointer"
                >
                  -
                </button>
                <span className="px-2 text-[12px] font-mono text-[#4A5468]">
                  {Math.round(zoom * 100)}%
                </span>
                <button
                  type="button"
                  onClick={() => setZoom((z) => Math.min(2.2, Number((z + 0.2).toFixed(1))))}
                  aria-label="Zoom in constellation"
                  className="px-2.5 py-1 rounded-lg border border-[#E8E6DF] bg-[#FAF9F6] text-[12px] font-mono text-[#161B26] hover:border-[#248FAD] cursor-pointer"
                >
                  +
                </button>
                <button
                  type="button"
                  onClick={() => setZoom(1)}
                  className="px-2.5 py-1 rounded-lg border border-[#E8E6DF] bg-[#FAF9F6] text-[12px] font-medium text-[#4A5468] hover:text-[#161B26] cursor-pointer"
                >
                  Reset
                </button>
              </div>
            </div>

            {constellation.rings.length > 1 && (
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => setActiveRing("all")}
                  className={`px-3 py-1 rounded-full text-[12px] font-semibold border transition-colors cursor-pointer ${
                    effectiveRing === "all"
                      ? "bg-[#248FAD] border-[#248FAD] text-white"
                      : "bg-[#FAF9F6] border-[#E8E6DF] text-[#4A5468] hover:text-[#161B26]"
                  }`}
                >
                  All ({filteredCitations.length})
                </button>
                {constellation.rings.map((ringIdx) => {
                  const ringCount = constellation.nodes.filter((n) => n.ring === ringIdx).length;
                  return (
                    <button
                      key={ringIdx}
                      type="button"
                      onClick={() => setActiveRing(ringIdx)}
                      className={`px-3 py-1 rounded-full text-[12px] font-semibold border transition-colors cursor-pointer ${
                        effectiveRing === ringIdx
                          ? "bg-[#248FAD] border-[#248FAD] text-white"
                          : "bg-[#FAF9F6] border-[#E8E6DF] text-[#4A5468] hover:text-[#161B26]"
                      }`}
                    >
                      Ring {ringIdx + 1} ({ringCount})
                    </button>
                  );
                })}
              </div>
            )}

            <div className="relative w-full h-[460px] bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl overflow-auto flex items-center justify-center">
              <svg
                viewBox={`${-visibleHalfSpan} ${-visibleHalfSpan} ${visibleHalfSpan * 2} ${visibleHalfSpan * 2}`}
                style={{
                  width: `${Math.round(zoom * 100)}%`,
                  height: `${Math.round(zoom * 100)}%`,
                  minWidth: "100%",
                  minHeight: "100%",
                }}
                className="block"
              >
                {constellation.ringRadii.map((radius, ringIdx) => {
                  if (effectiveRing !== "all" && effectiveRing !== ringIdx) return null;
                  return (
                    <circle
                      key={`ring-${ringIdx}`}
                      cx="0"
                      cy="0"
                      r={radius}
                      fill="none"
                      stroke="#E8E6DF"
                      strokeDasharray="4 4"
                      strokeWidth="1"
                    />
                  );
                })}

                {visibleNodes.map((node) => {
                  const isSelected = activeCitation?.id === node.citation.id;
                  const facet = prismSpectrum.getFacetByIndex(node.index);
                  return (
                    <line
                      key={`edge-${node.citation.id}`}
                      x1="0"
                      y1="0"
                      x2={node.x}
                      y2={node.y}
                      stroke={isSelected ? facet.base : facet.borderTint}
                      strokeOpacity={isSelected ? 1 : 0.65}
                      strokeWidth={isSelected ? "2.6" : "1.4"}
                    />
                  );
                })}

                <g>
                  <circle cx="0" cy="0" r="38" fill="#161B26" />
                  <text
                    x="0"
                    y="-4"
                    textAnchor="middle"
                    fill="#FFFFFF"
                    fontSize="12"
                    fontWeight="bold"
                    fontFamily="sans-serif"
                  >
                    Paper
                  </text>
                  <text
                    x="0"
                    y="14"
                    textAnchor="middle"
                    fill="#F6BE32"
                    fontSize="11"
                    fontFamily="monospace"
                  >
                    {paper.publication_year || "PDF"}
                  </text>
                </g>

                {visibleNodes.map((node) => {
                  const cit = node.citation;
                  const isSelected = activeCitation?.id === cit.id;
                  const facet = prismSpectrum.getFacetByIndex(idx);
                  const shortTitle =
                    cit.title.length > 14 ? `${cit.title.slice(0, 14)}...` : cit.title;

                  return (
                    <g
                      key={cit.id}
                      role="button"
                      tabIndex={0}
                      aria-label={`Inspect citation ${cit.citation_key || idx + 1}: ${cit.title}`}
                      onClick={() => setSelectedCitationId(cit.id)}
                      onKeyDown={(e) => {
                        if (e.key === "Enter" || e.key === " ") {
                          e.preventDefault();
                          setSelectedCitationId(cit.id);
                        }
                      }}
                      className="cursor-pointer focus:outline-none"
                    >
                      <title>{`${keyLabel} — ${cit.title}`}</title>
                      <circle
                        cx={node.x}
                        cy={node.y}
                        r={nodeRadius}
                        fill={isSelected ? facet.base : "#FFFFFF"}
                        stroke={facet.base}
                        strokeWidth={isSelected ? "3" : "2.2"}
                      />
                      <text
                        x={node.x}
                        y={node.y + 4}
                        textAnchor="middle"
                        fill={isSelected ? "#FFFFFF" : "#161B26"}
                        fontSize={keyLabel.length > 5 ? "9.5" : "11"}
                        fontWeight="bold"
                        fontFamily="monospace"
                      >
                        {cit.citation_key || `[${idx + 1}]`}
                      </text>
                      <text
                        x={x}
                        y={y + 40}
                        textAnchor="middle"
                        fill="#4A5468"
                        fontSize="12"
                        fontFamily="sans-serif"
                      >
                        {shortTitle}
                      </text>
                      {showCaption && (
                        <text
                          x={node.x}
                          y={node.y + nodeRadius + 14}
                          textAnchor="middle"
                          fill="#4A5468"
                          fontSize="11"
                          fontFamily="sans-serif"
                        >
                          {cit.title.length > 16 ? `${cit.title.slice(0, 14)}...` : cit.title}
                        </text>
                      )}
                    </g>
                  );
                })}
              </svg>
            </div>
          </div>

          <div className="lg:col-span-4 bg-white border border-[#E8E6DF] rounded-[28px] p-6 md:p-7 flex flex-col justify-between">
            {activeCitation ? (
              <div>
                <div className="flex items-center justify-between pb-4 mb-4 border-b border-[#E8E6DF]">
                  <span className="bg-[#ECF8FC] border border-[#B6E2EF] text-[#14667D] font-mono text-[13px] font-bold px-3 py-1 rounded-full">
                    {activeCitation.citation_key || "Ref"}
                  </span>
                  <span className="text-[13px] font-mono text-[#4A5468]">
                    {activeCitation.year || "Publication"}
                  </span>
                </div>

                <h3 className="font-editorial text-xl font-semibold text-[#161B26] leading-snug mb-2">
                  {activeCitation.title}
                </h3>

                {activeCitation.authors && activeCitation.authors.length > 0 && (
                  <p className="text-[14px] text-[#4A5468] mb-3">
                    {activeCitation.authors.join(", ")}
                  </p>
                )}

                {activeCitation.venue && (
                  <p className="text-[13px] text-[#6E788C] mb-4">{activeCitation.venue}</p>
                )}

                {activeCitation.raw_reference && (
                  <p className="text-[13px] text-[#5C667A] leading-relaxed mb-4">
                    {activeCitation.raw_reference}
                  </p>
                )}

                {activeCitation.citation_context && (
                  <div className="bg-[#ECF8FC]/70 border-l-3 border-[#248FAD] p-4 rounded-r-2xl mb-5">
                    <span className="text-[12px] font-semibold text-[#14667D] block mb-1">
                      Context in Paper
                    </span>
                    <p className="text-[14px] text-[#161B26] leading-relaxed">
                      {activeCitation.citation_context}
                    </p>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-12 text-[#4A5468] text-[14px]">
                Select a citation node to inspect details.
              </div>
            )}

            {activeCitation && (
              <div className="pt-4 border-t border-[#E8E6DF] flex flex-col gap-2.5">
                {activeCitation.doi && (
                  <a
                    href={
                      activeCitation.doi.startsWith("http")
                        ? activeCitation.doi
                        : `https://doi.org/${activeCitation.doi}`
                    }
                    target="_blank"
                    rel="noreferrer"
                    className="btn-prism min-h-[42px] w-full text-[13px] py-2 px-4 text-center flex items-center justify-center gap-2"
                  >
                    <PrismIcon name="open_in_new" size={16} />
                    <span>View via DOI</span>
                  </a>
                )}
                {activeCitation.url && (
                  <a
                    href={activeCitation.url}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-prism-ghost min-h-[42px] w-full text-[13px] py-2 px-4 text-center flex items-center justify-center gap-2"
                  >
                    <PrismIcon name="link" size={16} />
                    <span>External Source</span>
                  </a>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
