"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { resultsApi, triggerBlobDownload, type FullAnalysisResult } from "@/lib/api";
import { useAuth } from "@/lib/context/AuthContext";
import { usePaperContext } from "@/lib/context/PaperContext";
import EmptyPaperState from "@/components/ui/EmptyPaperState";
import MathMarkdown from "@/components/ui/MathMarkdown";
import NotesDrawer from "@/components/notes/NotesDrawer";

export default function ComprehensionReaderPage() {
  const { selectedPaper } = usePaperContext();
  const { profile } = useAuth();

  const [result, setResult] = useState<FullAnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [activeOrder, setActiveOrder] = useState<number>(1);
  const [notesOpen, setNotesOpen] = useState(false);

  const loadResult = useCallback(async () => {
    if (!selectedPaper) {
      setResult(null);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const data = await resultsApi.get(selectedPaper.id);
      setResult(data);
      if (data.comprehension_document?.sections?.length) {
        setActiveOrder(data.comprehension_document.sections[0].order);
      }
    } catch {
      setResult(null);
    } finally {
      setLoading(false);
    }
  }, [selectedPaper]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadResult();
    }, 0);
    return () => clearTimeout(timer);
  }, [loadResult]);

  if (!selectedPaper) {
    return (
      <EmptyPaperState
        pageName="4–5 Section Comprehension"
        description="Pick a paper from your Paper Bank or upload a PDF to generate its 4–5 section comprehension document."
      />
    );
  }

  const handleRegenerate = async () => {
    setRegenerating(true);
    try {
      const updated = await resultsApi.regenerate(selectedPaper.id);
      setResult(updated);
    } finally {
      setRegenerating(false);
    }
  };

  const compDoc = result?.comprehension_document;
  const figuresById = new Map(
    (result?.figures || []).map((f, idx) => [f.figure_number || `fig_${idx + 1}`, f])
  );

  return (
    <div className="max-w-5xl mx-auto px-6 md:px-10 py-8 font-sans">
      {/* Header Card */}
      <div className="bg-white border border-[#E5E7EB] rounded-2xl p-6 md:p-8 mb-6">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex flex-wrap items-center gap-2 text-xs text-[#646873] font-mono">
            <span className="font-semibold text-[#F05A28]">
              {compDoc ? `${compDoc.sections.length}-Section Comprehension` : "Flagship Comprehension"}
            </span>
            {profile && (
              <span>· {profile.academic_level} · {profile.math_comfort_level}</span>
            )}
            {result?.thinking_mode && result.thinking_mode !== "off" && (
              <span>· thinking:{result.thinking_mode}</span>
            )}
            <Link href="/settings" className="text-[#646873] hover:text-[#171717] underline ml-1">
              Calibrate
            </Link>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setNotesOpen(true)}
              className="btn-primary px-4 py-1.5 text-xs flex items-center gap-1.5 cursor-pointer"
            >
              <span className="material-symbols-outlined text-[16px]">edit_note</span>
              <span>Structured Notes</span>
            </button>

            {result && (
              <>
                <button
                  type="button"
                  onClick={async () => {
                    const { blob, filename } = await resultsApi.exportDocument(selectedPaper.id, "md");
                    triggerBlobDownload(blob, filename);
                  }}
                  className="px-3.5 py-1.5 rounded-full border border-[#E5E7EB] bg-white text-xs font-semibold text-[#171717] hover:bg-[#F7F8FA] cursor-pointer"
                >
                  Export .md
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    const { blob, filename } = await resultsApi.exportDocument(selectedPaper.id, "pdf");
                    triggerBlobDownload(blob, filename);
                  }}
                  className="px-3.5 py-1.5 rounded-full border border-[#E5E7EB] bg-white text-xs font-semibold text-[#171717] hover:bg-[#F7F8FA] cursor-pointer"
                >
                  Export .pdf
                </button>
              </>
            )}
          </div>
        </div>

        <h1 className="text-2xl md:text-3xl font-bold text-[#171717] leading-tight mb-2">
          {selectedPaper.title}
        </h1>
        <p className="text-xs text-[#646873]">
          {selectedPaper.authors?.join(", ") || "Unknown Authors"}
          {selectedPaper.venue ? ` • ${selectedPaper.venue}` : ""}
          {selectedPaper.publication_year ? ` (${selectedPaper.publication_year})` : ""}
        </p>

        {/* Secondary Deep Views Strip */}
        <div className="flex flex-wrap items-center gap-4 mt-5 pt-4 border-t border-[#E5E7EB] text-xs">
          <span className="text-[#9CA3AF] font-medium">Deep Dive:</span>
          <Link href="/intuition" className="font-medium text-[#646873] hover:text-[#F05A28]">
            Math Intuition
          </Link>
          <Link href="/citation-map" className="font-medium text-[#646873] hover:text-[#F05A28]">
            Citation Map
          </Link>
          <Link href="/future-work" className="font-medium text-[#646873] hover:text-[#F05A28]">
            Research Gaps &amp; Future Work
          </Link>
        </div>
      </div>

      {/* Profile Mismatch or Missing Comprehension Banner */}
      {result && (result.profile_mismatch || !compDoc) && (
        <div className="mb-6 p-4 rounded-2xl bg-[#FFF1EB] border border-[#F05A28]/30 flex flex-wrap items-center justify-between gap-3">
          <div className="text-xs text-[#171717]">
            <strong>
              {!compDoc
                ? "Generate the 4–5 Section Comprehension Document for this paper."
                : "Your background profile changed since this summary was generated."}
            </strong>
            <p className="text-[#646873] mt-0.5">
              Cached by profile hash so switching back never wastes LLM tokens.
            </p>
          </div>
          <button
            type="button"
            disabled={regenerating}
            onClick={handleRegenerate}
            className="btn-primary px-5 py-2 text-xs cursor-pointer"
          >
            {regenerating ? "Synthesizing..." : "Generate for Active Profile"}
          </button>
        </div>
      )}

      {loading ? (
        <div className="bg-white border border-[#E5E7EB] rounded-2xl p-10 text-center text-sm text-[#646873]">
          Loading comprehension document...
        </div>
      ) : !result ? (
        <div className="bg-white border border-[#E5E7EB] rounded-2xl p-10 text-center">
          <p className="text-base font-bold text-[#171717] mb-1">Analysis is still processing or not started</p>
          <p className="text-xs text-[#646873] mb-5">
            Click below to synthesize the 4–5 Section Comprehension Document immediately.
          </p>
          <button
            type="button"
            disabled={regenerating}
            onClick={handleRegenerate}
            className="btn-primary px-6 py-2.5 text-xs cursor-pointer"
          >
            {regenerating ? "Synthesizing..." : "Synthesize 4–5 Section Document"}
          </button>
        </div>
      ) : compDoc ? (
        <>
          {/* Executive Takeaway */}
          <div className="bg-white border border-[#E5E7EB] border-l-2 border-l-[#F05A28] rounded-2xl p-5 mb-6">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#F05A28] mb-1">
              Executive Takeaway
            </p>
            <MathMarkdown content={compDoc.executive_takeaway} className="text-[#171717]" />
          </div>

          {/* Sticky 4–5 Section Jump Outline */}
          <div className="sticky top-20 z-20 bg-white/95 backdrop-blur-xs border border-[#E5E7EB] rounded-2xl p-2 mb-6 flex flex-wrap gap-1.5 shadow-2xs">
            {compDoc.sections.map((sec) => {
              const active = activeOrder === sec.order;
              return (
                <a
                  key={sec.order}
                  href={`#comp-section-${sec.order}`}
                  onClick={() => setActiveOrder(sec.order)}
                  className={`px-3.5 py-1.5 rounded-full text-xs font-semibold transition-colors ${
                    active
                      ? "bg-[#F05A28] text-white"
                      : "bg-[#F7F8FA] text-[#646873] hover:text-[#171717]"
                  }`}
                >
                  {sec.order}. {sec.title}
                </a>
              );
            })}
          </div>

          {/* The 4–5 Comprehension Sections */}
          <div className="space-y-5">
            {compDoc.sections.map((sec) => (
              <section
                key={sec.order}
                id={`comp-section-${sec.order}`}
                className="bg-white border border-[#E5E7EB] rounded-2xl p-6 md:p-7 scroll-mt-36"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                  <div className="flex items-center gap-2.5">
                    <span className="w-7 h-7 rounded-full bg-[#FFF1EB] text-[#F05A28] text-xs font-bold flex items-center justify-center">
                      {sec.order}
                    </span>
                    <h2 className="text-lg font-bold text-[#171717]">{sec.title}</h2>
                  </div>

                  {sec.source_pages?.length > 0 && (
                    <span className="text-[11px] font-mono text-[#9CA3AF] bg-[#F7F8FA] px-2.5 py-0.5 rounded-full border border-[#E5E7EB]">
                      pp. {sec.source_pages.join(", ")}
                    </span>
                  )}
                </div>

                <MathMarkdown content={sec.summary} className="mb-4" />

                {sec.key_points?.length > 0 && (
                  <div className="bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl p-4 mb-4">
                    <p className="text-[11px] font-bold uppercase tracking-wider text-[#9CA3AF] mb-2">
                      Key Takeaways
                    </p>
                    <ul className="space-y-1.5">
                      {sec.key_points.map((pt, idx) => (
                        <li key={idx} className="flex items-start gap-2 text-xs text-[#171717]">
                          <span className="w-1.5 h-1.5 rounded-full bg-[#F05A28] mt-1.5 shrink-0" />
                          <span>{pt}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Referenced Extracted Figures */}
                {sec.figure_ids?.length > 0 && (
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
                    {sec.figure_ids.map((fid) => {
                      const fig = figuresById.get(fid);
                      return (
                        <div key={fid} className="p-3 rounded-xl border border-[#E5E7EB] bg-[#F7F8FA]">
                          <p className="text-xs font-bold text-[#2585F4] mb-0.5">{fid}</p>
                          <p className="text-[11px] text-[#646873]">
                            {fig?.caption || "Referenced figure extracted from paper"}
                          </p>
                        </div>
                      );
                    })}
                  </div>
                )}

                {sec.terminology?.length > 0 && (
                  <div className="flex flex-wrap gap-2 pt-2">
                    {sec.terminology.map((term, tIdx) => (
                      <div
                        key={tIdx}
                        className="px-3 py-2 rounded-xl bg-[#F7F8FA] border border-[#E5E7EB] text-xs max-w-md"
                      >
                        <span className="font-bold text-[#171717]">{term.term}: </span>
                        <span className="text-[#646873]">{term.simple_explanation}</span>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            ))}
          </div>
        </>
      ) : (
        /* Graceful fallback if a seeded legacy paper only has section_overview */
        <div className="space-y-4">
          <div className="bg-white border border-[#E5E7EB] rounded-2xl p-6">
            <h2 className="text-base font-bold text-[#171717] mb-2">High-Level Overview</h2>
            <p className="text-sm text-[#646873]">{result.section_overview.high_level_summary}</p>
          </div>
        </div>
      )}

      <NotesDrawer paperId={selectedPaper.id} isOpen={notesOpen} onClose={() => setNotesOpen(false)} />
    </div>
  );
}
