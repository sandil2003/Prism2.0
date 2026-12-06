"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePaperContext } from "@/lib/context/PaperContext";
import { fetchPaperCitations, CitationItem } from "@/lib/api";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import EmptyPaperState from "@/components/ui/EmptyPaperState";

export default function CitationMapPage() {
  const { selectedPaper } = usePaperContext();
  const [citations, setCitations] = useState<CitationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<"list" | "network">("list");
  const [selectedCitationId, setSelectedCitationId] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    let isMounted = true;
    const timer = setTimeout(() => {
      if (!selectedPaper) {
        if (isMounted) {
          setCitations([]);
          setLoading(false);
        }
        return;
      }
      setLoading(true);
      fetchPaperCitations(selectedPaper.id)
        .then((items) => {
          if (isMounted) {
            setCitations(items);
            if (items.length > 0) setSelectedCitationId(items[0].id);
            setLoading(false);
          }
        })
        .catch(() => {
          if (isMounted) setLoading(false);
        });
    }, 0);

    return () => {
      isMounted = false;
      clearTimeout(timer);
    };
  }, [selectedPaper]);

  if (!selectedPaper) {
    return (
      <EmptyPaperState
        pageName="Citation Map"
        description="Select a paper from your Paper Bank to inspect its references, citation context, and lineage network."
      />
    );
  }

  const filteredCitations = citations.filter((c) => {
    if (!searchQuery) return true;
    const q = searchQuery.toLowerCase();
    return (
      c.title.toLowerCase().includes(q) ||
      (c.authors && c.authors.some((a) => a.toLowerCase().includes(q))) ||
      (c.venue && c.venue.toLowerCase().includes(q)) ||
      (c.citation_context && c.citation_context.toLowerCase().includes(q))
    );
  });

  const activeCitation = citations.find((c) => c.id === selectedCitationId) || citations[0];

  return (
    <div className="max-w-6xl mx-auto px-6 sm:px-10 py-10 md:py-12 font-sans space-y-7">
      <header>
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#ECF8FC] border border-[#B6E2EF] text-[13px] font-semibold text-[#14667D]">
            <span className="w-2 h-2 rounded-full bg-[#248FAD]" />
            <span>
              Cerulean Facet · {selectedPaper.venue || "Academic Paper"} ·{" "}
              {selectedPaper.publication_year || "Paper"}
            </span>
          </div>

          <Link
            href="/future-work"
            className="btn-prism-ghost min-h-[40px] text-[13px] px-4 py-2 inline-flex items-center gap-1.5"
          >
            <span>Explore Future Work</span>
            <span className="material-symbols-outlined text-[16px]">arrow_forward</span>
          </Link>
        </div>

        <h1 className="font-editorial text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15] mb-2.5">
          Citation Lineage &amp; References
        </h1>
        <p className="text-[15px] text-[#4A5468] max-w-3xl leading-relaxed">
          Extracted references and in-paper citation context for{" "}
          <strong className="text-[#161B26] font-semibold">{selectedPaper.title}</strong>.
        </p>
      </header>

      <div className="bg-white border border-[#E8E6DF] rounded-[24px] p-4 md:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="inline-flex items-center bg-[#FAF9F6] border border-[#E8E6DF] p-1.5 rounded-full self-start">
          <button
            type="button"
            onClick={() => setViewMode("list")}
            className={`min-h-[38px] flex items-center gap-2 px-4 py-1.5 rounded-full text-[13px] font-semibold transition-colors cursor-pointer ${
              viewMode === "list"
                ? "bg-[#248FAD] text-white"
                : "text-[#4A5468] hover:text-[#161B26]"
            }`}
          >
            <span className="material-symbols-outlined text-[18px]">format_list_numbered</span>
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
            <span className="material-symbols-outlined text-[18px]">account_tree</span>
            <span>Lineage Constellation</span>
          </button>
        </div>

        <div className="flex items-center gap-3.5">
          <span className="text-[13px] text-[#4A5468] font-mono hidden md:inline">
            {citations.length} references
          </span>
          <div className="relative w-full sm:w-72">
            <span className="material-symbols-outlined absolute left-3.5 top-1/2 -translate-y-1/2 text-[#6E788C] text-[18px]">
              search
            </span>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search citations..."
              className="w-full min-h-[42px] pl-10 pr-4 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-full text-[14px] text-[#161B26] placeholder:text-[#6E788C] focus:bg-white focus:outline-none focus:border-[#248FAD]"
            />
          </div>
        </div>
      </div>

      {loading ? (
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
                      {cit.year && (
                        <span className="font-mono text-[#161B26]">· {cit.year}</span>
                      )}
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
                          href={
                            cit.doi.startsWith("http")
                              ? cit.doi
                              : `https://doi.org/${cit.doi}`
                          }
                          target="_blank"
                          rel="noreferrer"
                          className="text-[#14667D] hover:underline flex items-center gap-1.5 font-semibold"
                        >
                          <span className="material-symbols-outlined text-[16px]">link</span>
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
                          <span className="material-symbols-outlined text-[16px]">
                            open_in_new
                          </span>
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
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 bg-white border border-[#E8E6DF] rounded-[28px] p-6 md:p-7 flex flex-col justify-between overflow-hidden">
            <div className="flex justify-between items-center mb-4 text-[14px]">
              <span className="font-semibold text-[#161B26]">Click any node to inspect</span>
              <span className="text-[#4A5468] font-mono text-[13px]">
                Center: Current Paper
              </span>
            </div>

            <div className="relative w-full aspect-[16/10] bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl overflow-hidden flex items-center justify-center">
              <svg viewBox="0 0 640 400" className="w-full h-full">
                {citations.slice(0, 8).map((cit, idx) => {
                  const angle =
                    (idx / Math.min(citations.length, 8)) * 2 * Math.PI - Math.PI / 2;
                  const radius = 142;
                  const x = 320 + radius * Math.cos(angle);
                  const y = 200 + radius * Math.sin(angle);
                  const isSelected = selectedCitationId === cit.id;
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
                    {selectedPaper.publication_year || "PDF"}
                  </text>
                </g>

                {citations.slice(0, 8).map((cit, idx) => {
                  const angle =
                    (idx / Math.min(citations.length, 8)) * 2 * Math.PI - Math.PI / 2;
                  const radius = 142;
                  const x = 320 + radius * Math.cos(angle);
                  const y = 200 + radius * Math.sin(angle);
                  const isSelected = selectedCitationId === cit.id;
                  const facet = prismSpectrum.getFacetByIndex(idx);

                  return (
                    <g
                      key={cit.id}
                      onClick={() => setSelectedCitationId(cit.id)}
                      className="cursor-pointer"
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
                        {cit.title.slice(0, 14)}...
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
                    <span className="material-symbols-outlined text-[16px]">open_in_new</span>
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
                    <span className="material-symbols-outlined text-[16px]">link</span>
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
