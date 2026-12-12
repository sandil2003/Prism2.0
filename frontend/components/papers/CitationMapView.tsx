"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { usePaper, usePaperCitations } from "@/lib/api/hooks";
import { usePaperContext } from "@/lib/context/PaperContext";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import EmptyPaperState from "@/components/ui/EmptyPaperState";
import PrismIcon from "@/components/ui/PrismIcon";

interface CitationMapViewProps {
  paperId: string;
}

export default function CitationMapView({ paperId }: CitationMapViewProps) {
  const { papers, selectedPaperId, selectPaper } = usePaperContext();
  const cachedPaper = useMemo(() => papers.find((p) => p.id === paperId) ?? null, [papers, paperId]);
  const { data: paper, isLoading: paperLoading } = usePaper(paperId, cachedPaper);
  const { data: fetchedCitations, isLoading: citationsLoading } = usePaperCitations(paperId);

  const citations = useMemo(() => fetchedCitations ?? [], [fetchedCitations]);
  const [viewMode, setViewMode] = useState<"list" | "network">("list");
  const [selectedCitationId, setSelectedCitationId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    if (paperId && paperId !== selectedPaperId) {
      selectPaper(paperId);
    }
  }, [paperId, selectedPaperId, selectPaper]);

  const filteredCitations = useMemo(() => {
    if (!searchQuery) return citations;
    const q = searchQuery.toLowerCase();
    return citations.filter(
      (c) =>
        c.title.toLowerCase().includes(q) ||
        (c.authors && c.authors.some((a) => a.toLowerCase().includes(q))) ||
        (c.venue && c.venue.toLowerCase().includes(q)) ||
        (c.citation_context && c.citation_context.toLowerCase().includes(q))
    );
  }, [citations, searchQuery]);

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

  const activeCitation = citations.find((c) => c.id === selectedCitationId) || citations[0];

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

      <div className="bg-white border border-[#E8E6DF] rounded-[24px] p-4 md:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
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
          <div className="relative w-full sm:w-72">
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

      {citationsLoading && !fetchedCitations ? (
        <div className="space-y-4 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 bg-white border border-[#E8E6DF] rounded-[24px]" />
          ))}
        </div>
      ) : citations.length === 0 ? (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center">
          <h3 className="font-editorial text-xl font-semibold text-[#161B26]">
            No citations extracted
          </h3>
          <p className="text-[14px] text-[#4A5468] mt-1.5">
            This paper did not have a standard references section detected.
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

                    <div className="flex flex-wrap items-center gap-2 text-[14px] text-[#4A5468] mb-4">
                      <span>{cit.authors?.join(", ") || "Authors"}</span>
                      {cit.year && <span className="font-mono text-[#161B26]">· {cit.year}</span>}
                      {cit.venue && <span>· {cit.venue}</span>}
                    </div>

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
                  </div>
                </div>
              </div>
            );
          })}
        </div>
        )
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 bg-white border border-[#E8E6DF] rounded-[28px] p-6 md:p-7 flex flex-col justify-between overflow-hidden">
            <div className="flex justify-between items-center mb-4 text-[14px]">
              <span className="font-semibold text-[#161B26]">Click any node to inspect</span>
              <span className="text-[#4A5468] font-mono text-[13px]">Center: Current Paper</span>
            </div>

            <div className="relative w-full aspect-[16/10] bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl overflow-hidden flex items-center justify-center">
              <svg viewBox="0 0 640 400" className="w-full h-full">
                {citations.slice(0, 8).map((cit, idx) => {
                  const angle = (idx / Math.min(citations.length, 8)) * 2 * Math.PI - Math.PI / 2;
                  const radius = 142;
                  const x = 320 + radius * Math.cos(angle);
                  const y = 200 + radius * Math.sin(angle);
                  const isSelected = activeCitation?.id === cit.id;
                  const facet = prismSpectrum.getFacetByIndex(idx);

                  return (
                    <line
                      key={cit.id}
                      x1="320"
                      y1="200"
                      x2={x}
                      y2={y}
                      stroke={isSelected ? facet.base : facet.borderTint}
                      strokeWidth={isSelected ? "3" : "1.8"}
                    />
                  );
                })}

                <g>
                  <circle cx="320" cy="200" r="42" fill="#161B26" />
                  <text
                    x="320"
                    y="196"
                    textAnchor="middle"
                    fill="#FFFFFF"
                    fontSize="12"
                    fontWeight="bold"
                    fontFamily="sans-serif"
                  >
                    Paper
                  </text>
                  <text
                    x="320"
                    y="214"
                    textAnchor="middle"
                    fill="#F6BE32"
                    fontSize="12"
                    fontFamily="monospace"
                  >
                    {paper.publication_year || "PDF"}
                  </text>
                </g>

                {citations.slice(0, 8).map((cit, idx) => {
                  const angle = (idx / Math.min(citations.length, 8)) * 2 * Math.PI - Math.PI / 2;
                  const radius = 142;
                  const x = 320 + radius * Math.cos(angle);
                  const y = 200 + radius * Math.sin(angle);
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
                      <circle
                        cx={x}
                        cy={y}
                        r="26"
                        fill={isSelected ? facet.base : "#FFFFFF"}
                        stroke={facet.base}
                        strokeWidth="2.5"
                      />
                      <text
                        x={x}
                        y={y + 4}
                        textAnchor="middle"
                        fill={isSelected ? "#FFFFFF" : "#161B26"}
                        fontSize="12"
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

                <p className="text-[14px] text-[#4A5468] mb-5">
                  {activeCitation.authors?.join(", ")}
                </p>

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