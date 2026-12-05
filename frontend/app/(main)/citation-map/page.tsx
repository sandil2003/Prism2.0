"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePaperContext } from "@/lib/context/PaperContext";
import { fetchPaperCitations, CitationItem } from "@/lib/api";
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
    <div className="max-w-6xl mx-auto px-6 md:px-10 py-8 md:py-10 font-sans">
      <header className="mb-8">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
          <div className="flex items-center gap-2 text-xs font-mono text-[#646873]">
            <span>{selectedPaper.venue || "Academic Paper"}</span>
            <span>·</span>
            <span>{selectedPaper.publication_year || "Paper"}</span>
          </div>

          <Link
            href="/future-work"
            className="text-xs font-semibold text-[#646873] hover:text-[#171717] bg-white border border-[#E5E7EB] px-3.5 py-1.5 rounded-full transition-colors inline-flex items-center gap-1"
          >
            <span>Explore Future Work</span>
            <span className="material-symbols-outlined text-[15px]">arrow_forward</span>
          </Link>
        </div>

        <h1 className="font-display text-2xl md:text-3xl font-bold text-[#171717] tracking-tight mb-2">
          Citation Lineage &amp; References
        </h1>
        <p className="text-sm text-[#646873] max-w-3xl leading-relaxed">
          Extracted references and in-paper citation context for <strong className="text-[#171717] font-semibold">{selectedPaper.title}</strong>.
        </p>
      </header>

      <div className="bg-white border border-[#E5E7EB] rounded-2xl p-4 mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="inline-flex items-center bg-[#F7F8FA] border border-[#E5E7EB] p-1 rounded-full self-start">
          <button
            type="button"
            onClick={() => setViewMode("list")}
            className={`flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold transition-colors cursor-pointer ${
              viewMode === "list"
                ? "bg-[#F05A28] text-white"
                : "text-[#646873] hover:text-[#171717]"
            }`}
          >
            <span className="material-symbols-outlined text-[16px]">format_list_numbered</span>
            <span>References List</span>
          </button>

          <button
            type="button"
            onClick={() => setViewMode("network")}
            className={`flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-semibold transition-colors cursor-pointer ${
              viewMode === "network"
                ? "bg-[#F05A28] text-white"
                : "text-[#646873] hover:text-[#171717]"
            }`}
          >
            <span className="material-symbols-outlined text-[16px]">account_tree</span>
            <span>Lineage Graph</span>
          </button>
        </div>

        <div className="flex items-center gap-3">
          <span className="text-xs text-[#9CA3AF] font-mono hidden md:inline">
            {citations.length} references
          </span>
          <div className="relative w-64">
            <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-[#9CA3AF] text-[16px]">
              search
            </span>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search citations..."
              className="w-full pl-8 pr-3 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs text-[#171717] placeholder:text-[#9CA3AF] focus:bg-white focus:outline-none focus:border-[#F05A28]"
            />
          </div>
        </div>
      </div>

      {loading ? (
        <div className="space-y-4 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 bg-white border border-[#E5E7EB] rounded-2xl" />
          ))}
        </div>
      ) : citations.length === 0 ? (
        <div className="bg-white border border-[#E5E7EB] rounded-2xl p-12 text-center">
          <h3 className="text-base font-bold text-[#171717]">No citations extracted</h3>
          <p className="text-xs text-[#646873] mt-1">This paper did not have a standard references section detected.</p>
        </div>
      ) : viewMode === "list" ? (
        <div className="space-y-3">
          {filteredCitations.map((cit) => (
            <div
              key={cit.id}
              className="bg-white border border-[#E5E7EB] rounded-2xl p-5 hover:border-[#F05A28]/30 transition-colors"
            >
              <div className="flex items-start gap-3.5">
                <div className="bg-[#F7F8FA] text-[#171717] font-mono text-xs font-bold px-2.5 py-1 rounded-lg shrink-0 border border-[#E5E7EB]">
                  {cit.citation_key || "[•]"}
                </div>

                <div className="flex-1 min-w-0">
                  <h3 className="text-base font-bold text-[#171717] leading-snug mb-1">
                    {cit.title}
                  </h3>

                  <div className="flex flex-wrap items-center gap-2 text-xs text-[#646873] mb-3">
                    <span>{cit.authors?.join(", ") || "Authors"}</span>
                    {cit.year && <span className="font-mono text-[#171717]">· {cit.year}</span>}
                    {cit.venue && <span>· {cit.venue}</span>}
                  </div>

                  {cit.citation_context && (
                    <div className="bg-[#F7F8FA] border-l-2 border-[#F05A28] p-3 rounded-r-xl mb-3">
                      <span className="text-[10px] font-bold text-[#9CA3AF] uppercase tracking-wider block mb-0.5">
                        In-Paper Context
                      </span>
                      <p className="text-xs text-[#171717] leading-relaxed">
                        {cit.citation_context}
                      </p>
                    </div>
                  )}

                  <div className="flex flex-wrap items-center gap-4 text-xs pt-2 border-t border-[#E5E7EB] font-mono">
                    {cit.doi && (
                      <a
                        href={cit.doi.startsWith("http") ? cit.doi : `https://doi.org/${cit.doi}`}
                        target="_blank"
                        rel="noreferrer"
                        className="text-[#F05A28] hover:underline flex items-center gap-1"
                      >
                        <span className="material-symbols-outlined text-[14px]">link</span>
                        <span>DOI: {cit.doi.replace("https://doi.org/", "")}</span>
                      </a>
                    )}
                    {cit.url && (
                      <a
                        href={cit.url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-[#171717] hover:underline flex items-center gap-1"
                      >
                        <span className="material-symbols-outlined text-[14px]">open_in_new</span>
                        <span>Source</span>
                      </a>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 bg-white border border-[#E5E7EB] rounded-2xl p-6 flex flex-col justify-between overflow-hidden">
            <div className="flex justify-between items-center mb-4 text-xs">
              <span className="font-semibold text-[#171717]">Click any node to inspect</span>
              <span className="text-[#9CA3AF] font-mono text-[11px]">Center: Current Paper</span>
            </div>

            <div className="relative w-full aspect-[16/10] bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl overflow-hidden flex items-center justify-center">
              <svg viewBox="0 0 600 380" className="w-full h-full">
                {citations.slice(0, 8).map((cit, idx) => {
                  const angle = (idx / Math.min(citations.length, 8)) * 2 * Math.PI - Math.PI / 2;
                  const radius = 135;
                  const x = 300 + radius * Math.cos(angle);
                  const y = 190 + radius * Math.sin(angle);
                  const isSelected = selectedCitationId === cit.id;

                  return (
                    <line
                      key={cit.id}
                      x1="300"
                      y1="190"
                      x2={x}
                      y2={y}
                      stroke={isSelected ? "#F05A28" : "#E5E7EB"}
                      strokeWidth={isSelected ? "2.5" : "1.5"}
                    />
                  );
                })}

                <g>
                  <circle cx="300" cy="190" r="38" fill="#171717" />
                  <text x="300" y="186" textAnchor="middle" fill="#FFFFFF" fontSize="10" fontWeight="bold" fontFamily="sans-serif">
                    Current Paper
                  </text>
                  <text x="300" y="200" textAnchor="middle" fill="#FFF1EB" fontSize="9" fontFamily="monospace">
                    {selectedPaper.publication_year || "PDF"}
                  </text>
                </g>

                {citations.slice(0, 8).map((cit, idx) => {
                  const angle = (idx / Math.min(citations.length, 8)) * 2 * Math.PI - Math.PI / 2;
                  const radius = 135;
                  const x = 300 + radius * Math.cos(angle);
                  const y = 190 + radius * Math.sin(angle);
                  const isSelected = selectedCitationId === cit.id;

                  return (
                    <g
                      key={cit.id}
                      onClick={() => setSelectedCitationId(cit.id)}
                      className="cursor-pointer"
                    >
                      <circle
                        cx={x}
                        cy={y}
                        r="24"
                        fill={isSelected ? "#F05A28" : "#FFFFFF"}
                        stroke={isSelected ? "#D94B1C" : "#E5E7EB"}
                        strokeWidth="2"
                      />
                      <text
                        x={x}
                        y={y + 4}
                        textAnchor="middle"
                        fill={isSelected ? "#FFFFFF" : "#171717"}
                        fontSize="10"
                        fontWeight="bold"
                        fontFamily="monospace"
                      >
                        {cit.citation_key || `[${idx + 1}]`}
                      </text>
                      <text
                        x={x}
                        y={y + 36}
                        textAnchor="middle"
                        fill="#646873"
                        fontSize="9"
                        fontFamily="sans-serif"
                      >
                        {cit.title.slice(0, 16)}...
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>
          </div>

          <div className="lg:col-span-4 bg-white border border-[#E5E7EB] rounded-2xl p-6 flex flex-col justify-between">
            {activeCitation ? (
              <div>
                <div className="flex items-center justify-between pb-3 mb-4 border-b border-[#E5E7EB]">
                  <span className="bg-[#FFF1EB] text-[#F05A28] font-mono text-xs font-bold px-2.5 py-0.5 rounded-full">
                    {activeCitation.citation_key || "Ref"}
                  </span>
                  <span className="text-xs font-mono text-[#9CA3AF]">
                    {activeCitation.year || "Publication"}
                  </span>
                </div>

                <h3 className="text-base font-bold text-[#171717] leading-snug mb-2">
                  {activeCitation.title}
                </h3>

                <p className="text-xs text-[#646873] mb-4">
                  {activeCitation.authors?.join(", ")}
                </p>

                {activeCitation.citation_context && (
                  <div className="bg-[#F7F8FA] border-l-2 border-[#F05A28] p-3.5 rounded-r-xl mb-4">
                    <span className="text-[10px] font-bold text-[#9CA3AF] uppercase tracking-wider block mb-1">
                      Context in Paper
                    </span>
                    <p className="text-xs text-[#171717] leading-relaxed">
                      {activeCitation.citation_context}
                    </p>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-12 text-[#9CA3AF] text-xs">
                Select a citation node to inspect details.
              </div>
            )}

            {activeCitation && (
              <div className="pt-4 border-t border-[#E5E7EB] flex flex-col gap-2">
                {activeCitation.doi && (
                  <a
                    href={activeCitation.doi.startsWith("http") ? activeCitation.doi : `https://doi.org/${activeCitation.doi}`}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-primary w-full text-xs py-2 px-3 text-center flex items-center justify-center gap-1.5"
                  >
                    <span className="material-symbols-outlined text-[14px]">open_in_new</span>
                    <span>View via DOI</span>
                  </a>
                )}
                {activeCitation.url && (
                  <a
                    href={activeCitation.url}
                    target="_blank"
                    rel="noreferrer"
                    className="w-full bg-[#F7F8FA] hover:bg-[#E5E7EB]/60 text-[#171717] border border-[#E5E7EB] text-xs font-semibold py-2 px-3 rounded-full text-center flex items-center justify-center gap-1.5"
                  >
                    <span className="material-symbols-outlined text-[14px]">link</span>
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
