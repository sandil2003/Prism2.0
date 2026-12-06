"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { resultsApi, triggerBlobDownload, type FullAnalysisResult } from "@/lib/api";
import { useAuth } from "@/lib/context/AuthContext";
import { usePaperContext } from "@/lib/context/PaperContext";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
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
    <div className="max-w-5xl mx-auto px-6 sm:px-10 py-10 md:py-12 font-sans space-y-7">
      {/* Editorial Paper Header Folio */}
      <div className="relative overflow-hidden bg-white border border-[#E8E6DF] rounded-[30px] p-7 md:p-10">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-20 -right-16 w-72 h-72 rounded-full blur-3xl opacity-30"
          style={{ background: "radial-gradient(circle, #F6BE32 0%, transparent 70%)" }}
        />

        <div className="relative z-10 flex flex-wrap items-center justify-between gap-4 mb-5">
          <div className="flex flex-wrap items-center gap-2.5 text-[13px] text-[#4A5468]">
            <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#FEF9E7] border border-[#F6DF98] font-semibold text-[#925305]">
              <span className="w-2 h-2 rounded-full bg-[#D89617]" />
              <span>
                {compDoc ? `${compDoc.sections.length}-Section Comprehension` : "Comprehension Reader"}
              </span>
            </span>
            {profile && (
              <span>
                {profile.academic_level} · {profile.math_comfort_level}
              </span>
            )}
            {result?.thinking_mode && result.thinking_mode !== "off" && (
              <span className="font-mono text-[#6E788C]">thinking:{result.thinking_mode}</span>
            )}
            <Link href="/settings" className="text-[#161B26] font-semibold hover:underline ml-1">
              Calibrate
            </Link>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => setNotesOpen(true)}
              className="btn-prism min-h-[42px] px-5 py-2 text-[14px] flex items-center gap-2 cursor-pointer"
            >
              <span className="material-symbols-outlined text-[18px]">edit_note</span>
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
                  className="btn-prism-ghost min-h-[42px] px-4 py-2 text-[13px] cursor-pointer"
                >
                  Export .md
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    const { blob, filename } = await resultsApi.exportDocument(selectedPaper.id, "pdf");
                    triggerBlobDownload(blob, filename);
                  }}
                  className="btn-prism-ghost min-h-[42px] px-4 py-2 text-[13px] cursor-pointer"
                >
                  Export .pdf
                </button>
              </>
            )}
          </div>
        </div>

        <h1 className="relative z-10 font-editorial text-3xl md:text-[40px] font-semibold text-[#161B26] leading-[1.14] mb-3">
          {selectedPaper.title}
        </h1>
        <p className="relative z-10 text-[15px] text-[#4A5468]">
          {selectedPaper.authors?.join(", ") || "Unknown Authors"}
          {selectedPaper.venue ? ` • ${selectedPaper.venue}` : ""}
          {selectedPaper.publication_year ? ` (${selectedPaper.publication_year})` : ""}
        </p>

        {/* Spectrum Deep Dive Strip */}
        <div className="relative z-10 flex flex-wrap items-center gap-5 mt-6 pt-5 border-t border-[#E8E6DF] text-[14px]">
          <span className="text-[#6E788C] font-medium">Continue exploring:</span>
          <Link href="/intuition" className="font-semibold text-[#0F7E4A] hover:underline">
            Math Intuition →
          </Link>
          <Link href="/citation-map" className="font-semibold text-[#14667D] hover:underline">
            Citation Map →
          </Link>
          <Link href="/future-work" className="font-semibold text-[#BF1E4B] hover:underline">
            Research Gaps &amp; Future Work →
          </Link>
        </div>
      </div>

      {/* Profile Mismatch or Missing Comprehension Banner */}
      {result && (result.profile_mismatch || !compDoc) && (
        <div className="p-5 md:p-6 rounded-3xl bg-[#FEF9E7] border border-[#F6DF98] flex flex-wrap items-center justify-between gap-4">
          <div className="text-[14px] text-[#161B26]">
            <strong>
              {!compDoc
                ? "Generate the 4–5 Section Comprehension Document for this paper."
                : "Your background profile changed since this guide was generated."}
            </strong>
            <p className="text-[#4A5468] mt-1">
              Cached by profile hash so switching profiles never wastes tokens.
            </p>
          </div>
          <button
            type="button"
            disabled={regenerating}
            onClick={handleRegenerate}
            className="btn-prism min-h-[44px] px-6 py-2.5 text-[14px] cursor-pointer"
          >
            {regenerating ? "Synthesizing..." : "Generate for Active Profile"}
          </button>
        </div>
      )}

      {loading ? (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center text-[15px] text-[#4A5468]">
          Loading comprehension document...
        </div>
      ) : !result ? (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center">
          <p className="font-editorial text-2xl font-semibold text-[#161B26] mb-2">
            Analysis is still processing or not started
          </p>
          <p className="text-[15px] text-[#4A5468] mb-6">
            Click below to synthesize the 4–5 Section Comprehension Document immediately.
          </p>
          <button
            type="button"
            disabled={regenerating}
            onClick={handleRegenerate}
            className="btn-prism min-h-[46px] px-7 py-2.5 text-[14px] cursor-pointer"
          >
            {regenerating ? "Synthesizing..." : "Synthesize 4–5 Section Document"}
          </button>
        </div>
      ) : compDoc ? (
        <>
          {/* Luminous Gold Executive Takeaway */}
          <div className="bg-gradient-to-br from-[#FEF9E7] to-[#FFFFFF] border border-[#F6DF98] rounded-[28px] p-7 md:p-8">
            <p className="text-[13px] font-semibold text-[#925305] mb-2">
              Executive Takeaway
            </p>
            <MathMarkdown content={compDoc.executive_takeaway} className="text-[#161B26]" />
          </div>

          {/* Sticky Spectral Section Jump Outline */}
          <div className="sticky top-[88px] z-20 glass-surface rounded-3xl p-2.5 flex flex-wrap gap-2">
            {compDoc.sections.map((sec, idx) => {
              const active = activeOrder === sec.order;
              const facet = prismSpectrum.getFacetByIndex(idx);
              return (
                <a
                  key={sec.order}
                  href={`#comp-section-${sec.order}`}
                  onClick={() => setActiveOrder(sec.order)}
                  className="min-h-[38px] px-4 py-2 rounded-full text-[13px] font-semibold transition-all inline-flex items-center gap-2"
                  style={
                    active
                      ? {
                          background: facet.gradient,
                          color: "#FFFFFF",
                        }
                      : {
                          backgroundColor: "#FAF9F6",
                          color: "#4A5468",
                        }
                  }
                >
                  <span>
                    {sec.order}. {sec.title}
                  </span>
                </a>
              );
            })}
          </div>

          {/* The 4–5 Comprehension Sections — Each Illuminated by a Prism Facet */}
          <div className="space-y-6">
            {compDoc.sections.map((sec, idx) => {
              const facet = prismSpectrum.getFacetByIndex(idx);
              return (
                <section
                  key={sec.order}
                  id={`comp-section-${sec.order}`}
                  className="bg-white border border-[#E8E6DF] rounded-[28px] p-7 md:p-9 scroll-mt-40"
                >
                  <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
                    <div className="flex items-center gap-3.5">
                      <span
                        className="w-9 h-9 rounded-2xl text-[14px] font-bold flex items-center justify-center shrink-0"
                        style={{
                          backgroundColor: facet.softWash,
                          color: facet.textOnSoft,
                          border: `1px solid ${facet.borderTint}`,
                        }}
                      >
                        {sec.order}
                      </span>
                      <h2 className="font-editorial text-2xl font-semibold text-[#161B26]">
                        {sec.title}
                      </h2>
                    </div>

                    {sec.source_pages?.length > 0 && (
                      <span className="text-[13px] font-mono text-[#4A5468] bg-[#FAF9F6] px-3.5 py-1 rounded-full border border-[#E8E6DF]">
                        pp. {sec.source_pages.join(", ")}
                      </span>
                    )}
                  </div>

                  <MathMarkdown content={sec.summary} className="mb-6" />

                  {sec.key_points?.length > 0 && (
                    <div
                      className="rounded-2xl p-5 md:p-6 mb-5 border"
                      style={{
                        backgroundColor: facet.softWash,
                        borderColor: facet.borderTint,
                      }}
                    >
                      <p
                        className="text-[13px] font-semibold mb-3"
                        style={{ color: facet.textOnSoft }}
                      >
                        Key Takeaways
                      </p>
                      <ul className="space-y-2.5">
                        {sec.key_points.map((pt, pIdx) => (
                          <li
                            key={pIdx}
                            className="flex items-start gap-3 text-[14px] text-[#161B26] leading-relaxed"
                          >
                            <span
                              className="w-2 h-2 rotate-45 mt-2 shrink-0 rounded-[2px]"
                              style={{ backgroundColor: facet.base }}
                            />
                            <span>{pt}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {sec.figure_ids?.length > 0 && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-5">
                      {sec.figure_ids.map((fid) => {
                        const fig = figuresById.get(fid);
                        return (
                          <div
                            key={fid}
                            className="p-4 rounded-2xl border border-[#B6E2EF] bg-[#ECF8FC]/60"
                          >
                            <p className="text-[13px] font-bold text-[#14667D] mb-1">{fid}</p>
                            <p className="text-[13px] text-[#4A5468] leading-relaxed">
                              {fig?.caption || "Referenced figure extracted from paper"}
                            </p>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {sec.terminology?.length > 0 && (
                    <div className="flex flex-wrap gap-2.5 pt-2">
                      {sec.terminology.map((term, tIdx) => (
                        <div
                          key={tIdx}
                          className="px-4 py-2.5 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF] text-[13px] max-w-md leading-relaxed"
                        >
                          <span className="font-semibold text-[#161B26]">{term.term}: </span>
                          <span className="text-[#4A5468]">{term.simple_explanation}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </section>
              );
            })}
          </div>
        </>
      ) : (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-7">
          <h2 className="font-editorial text-xl font-semibold text-[#161B26] mb-2">
            High-Level Overview
          </h2>
          <p className="text-[15px] text-[#4A5468] leading-relaxed">
            {result.section_overview.high_level_summary}
          </p>
        </div>
      )}

      <NotesDrawer paperId={selectedPaper.id} isOpen={notesOpen} onClose={() => setNotesOpen(false)} />
    </div>
  );
}
