"use client";

import { useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { resultsApi, triggerBlobDownload } from "@/lib/api";
import { useAnalysisResult, usePaper } from "@/lib/api/hooks";
import { useAuth } from "@/lib/context/AuthContext";
import { usePaperContext } from "@/lib/context/PaperContext";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import EmptyPaperState from "@/components/ui/EmptyPaperState";
import MathMarkdown from "@/components/ui/MathMarkdown";
import PrismIcon from "@/components/ui/PrismIcon";
import PaperFigureCard from "./PaperFigureCard";

const NotesDrawer = dynamic(() => import("@/components/notes/NotesDrawer"), {
  ssr: false,
});

interface ComprehensionReaderViewProps {
  paperId: string;
}

export default function ComprehensionReaderView({ paperId }: ComprehensionReaderViewProps) {
  const { papers, selectedPaperId, selectPaper } = usePaperContext();
  const { profile } = useAuth();

  const cachedPaper = useMemo(() => papers.find((p) => p.id === paperId) ?? null, [papers, paperId]);
  const { data: paper, isLoading: paperLoading } = usePaper(paperId, cachedPaper);
  const {
    data: result,
    isLoading: resultLoading,
    mutate: mutateResult,
  } = useAnalysisResult(paperId);

  const [regenerating, setRegenerating] = useState(false);
  const [regenStep, setRegenStep] = useState<string | null>(null);
  const [exportingFormat, setExportingFormat] = useState<"md" | "pdf" | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [selectedOutline, setSelectedOutline] = useState<{ paperId: string; order: number } | null>(
    null
  );
  const [notesOpen, setNotesOpen] = useState(false);

  useEffect(() => {
    if (paperId && paperId !== selectedPaperId) {
      selectPaper(paperId);
    }
  }, [paperId, selectedPaperId, selectPaper]);

  const compDoc = result?.comprehension_document;
  const activeOrder =
    selectedOutline &&
    selectedOutline.paperId === paperId &&
    compDoc?.sections?.some((sec) => sec.order === selectedOutline.order)
      ? selectedOutline.order
      : compDoc?.sections?.[0]?.order ?? 1;

  const figuresById = useMemo(
    () =>
      new Map(
        (result?.figures || []).map((f, idx) => [f.figure_number || `fig_${idx + 1}`, f])
      ),
    [result?.figures]
  );

  const handleRegenerate = async () => {
    setActionError(null);
    setRegenerating(true);
    setRegenStep("Queueing profile synthesis...");
    try {
      const updated = await resultsApi.regenerate(paperId, (ev) => {
        setRegenStep(ev.current_step || ev.status);
      });
      await mutateResult(updated, { revalidate: false });
      if (updated.comprehension_document?.sections?.length) {
        setSelectedOutline({ paperId, order: updated.comprehension_document.sections[0].order });
      }
    } catch (err: unknown) {
      setActionError(
        err instanceof Error ? err.message : "Could not synthesize comprehension document."
      );
    } finally {
      setRegenerating(false);
      setRegenStep(null);
    }
  };

  if (paperLoading && !paper) {
    return (
      <div className="max-w-5xl mx-auto px-4 sm:px-10 py-8 sm:py-12 text-[15px] text-[#4A5468]">
        Loading paper...
      </div>
    );
  }

  if (!paper) {
    return (
      <EmptyPaperState
        pageName="Summary"
        description="Pick a paper from your Paper Bank or upload a PDF to generate its Summary."
      />
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-10 py-6 md:py-12 font-sans space-y-6 md:space-y-7">
      <div className="relative overflow-hidden bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[30px] p-5 sm:p-7 md:p-10">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-20 -right-16 w-72 h-72 rounded-full blur-3xl opacity-30"
          style={{ background: "radial-gradient(circle, #F6BE32 0%, transparent 70%)" }}
        />

        <div className="relative z-10 flex flex-wrap items-center justify-between gap-4 mb-5">
          <div className="flex flex-wrap items-center gap-2 text-[13px] text-[#4A5468]">
            {profile && (
              <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[13px] text-[#4A5468]">
                <span className="font-semibold text-[#161B26]">{profile.academic_level}</span>
                <span aria-hidden="true" className="text-[#CFCBC0]">·</span>
                <span>{profile.math_comfort_level}</span>
              </span>
            )}
            {result?.thinking_mode && result.thinking_mode !== "off" && (
              <span className="px-3 py-1.5 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] font-mono text-[12px] text-[#596377]">
                thinking:{result.thinking_mode}
              </span>
            )}
            <Link
              href="/settings"
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white border border-[#E8E6DF] text-[13px] font-semibold text-[#161B26] hover:bg-[#FAF9F6] hover:border-[#CFCBC0] transition-colors"
            >
              <PrismIcon name="tune" size={14} className="text-[#4A5468]" />
              <span>Calibrate</span>
            </Link>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              data-testid="open-notes-btn"
              type="button"
              onClick={() => setNotesOpen(true)}
              className="btn-prism min-h-[42px] px-5 py-2 text-[14px] flex items-center gap-2 cursor-pointer"
            >
              <PrismIcon name="edit_note" size={18} />
              <span>Structured Notes</span>
            </button>

            {result && (
              <>
                <button
                  data-testid="export-md-btn"
                  type="button"
                  disabled={exportingFormat !== null}
                  onClick={async () => {
                    setActionError(null);
                    setExportingFormat("md");
                    try {
                      const { blob, filename } = await resultsApi.exportDocument(paper.id, "md");
                      triggerBlobDownload(blob, filename);
                    } catch (err: unknown) {
                      setActionError(
                        err instanceof Error ? err.message : "Could not export Markdown."
                      );
                    } finally {
                      setExportingFormat(null);
                    }
                  }}
                  className="btn-prism-ghost min-h-[42px] px-4 py-2 text-[13px] cursor-pointer disabled:opacity-60"
                >
                  {exportingFormat === "md" ? "Exporting..." : "Export .md"}
                </button>
                <button
                  data-testid="export-pdf-btn"
                  type="button"
                  disabled={exportingFormat !== null}
                  onClick={async () => {
                    setActionError(null);
                    setExportingFormat("pdf");
                    try {
                      const { blob, filename } = await resultsApi.exportDocument(paper.id, "pdf");
                      triggerBlobDownload(blob, filename);
                    } catch (err: unknown) {
                      setActionError(
                        err instanceof Error ? err.message : "Could not export PDF."
                      );
                    } finally {
                      setExportingFormat(null);
                    }
                  }}
                  className="btn-prism-ghost min-h-[42px] px-4 py-2 text-[13px] cursor-pointer disabled:opacity-60"
                >
                  {exportingFormat === "pdf" ? "Exporting..." : "Export .pdf"}
                </button>
              </>
            )}
          </div>
        </div>

        <h1 className="relative z-10 font-editorial text-2xl sm:text-3xl md:text-[40px] font-semibold text-[#161B26] leading-[1.15] mb-3">
          {paper.title}
        </h1>
        <p className="relative z-10 text-[14px] sm:text-[15px] text-[#4A5468]">
          {paper.authors?.join(", ") || "Unknown Authors"}
          {paper.venue ? ` • ${paper.venue}` : ""}
          {paper.publication_year ? ` (${paper.publication_year})` : ""}
        </p>

        <div className="relative z-10 flex flex-wrap items-center gap-x-4 gap-y-2.5 sm:gap-5 mt-5 sm:mt-6 pt-4 sm:pt-5 border-t border-[#E8E6DF] text-[13px] sm:text-[14px]">
          <span className="text-[#596377] font-medium">Continue exploring:</span>
          <Link href={`/papers/${paper.id}/intuition`} className="font-semibold text-[#0F7E4A] hover:underline">
            Math Intuition →
          </Link>
          <Link href={`/papers/${paper.id}/citations`} className="font-semibold text-[#14667D] hover:underline">
            Citation Map →
          </Link>
          <Link href={`/papers/${paper.id}/future`} className="font-semibold text-[#BF1E4B] hover:underline">
            Research Gaps &amp; Future Work →
          </Link>
        </div>
      </div>

      {actionError && (
        <div
          data-testid="comprehension-error"
          role="alert"
          className="p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[14px] text-[#931338] flex items-center justify-between gap-3"
        >
          <div className="flex items-center gap-2.5">
            <PrismIcon name="error" size={18} className="text-[#BF1E4B]" />
            <span>{actionError}</span>
          </div>
          <button
            type="button"
            aria-label="Dismiss error"
            onClick={() => setActionError(null)}
            className="text-[#BF1E4B] font-bold px-2 py-0.5 cursor-pointer"
          >
            ✕
          </button>
        </div>
      )}

      {result && (result.profile_mismatch || !compDoc) && (
        <div data-testid="profile-mismatch-banner" className="p-5 md:p-6 rounded-3xl bg-[#FEF9E7] border border-[#F6DF98] flex flex-wrap items-center justify-between gap-4">
          <div className="text-[14px] text-[#161B26]">
            <strong>
              {!compDoc
                ? "Generate the Summary for this paper."
                : "Your background profile changed since this Summary was generated."}
            </strong>
            <p className="text-[#4A5468] mt-1">
              {regenStep || "Cached by profile hash so switching profiles never wastes tokens."}
            </p>
          </div>
          <button
            data-testid="regenerate-btn"
            type="button"
            disabled={regenerating}
            onClick={handleRegenerate}
            className="btn-prism min-h-[44px] px-6 py-2.5 text-[14px] cursor-pointer"
          >
            {regenerating ? "Synthesizing..." : "Generate for Active Profile"}
          </button>
        </div>
      )}

      {paper.status === "FAILED" && !result ? (
        <div
          data-testid="docling-parse-error"
          className="bg-[#FDF1F4] border border-[#F5C2CF] rounded-[28px] p-8 md:p-10 text-center space-y-3"
        >
          <div className="w-12 h-12 mx-auto rounded-2xl bg-white border border-[#F5C2CF] flex items-center justify-center text-[#BF1E4B]">
            <PrismIcon name="error" size={22} />
          </div>
          <h2 className="font-editorial text-2xl font-semibold text-[#9B163B]">
            Unable to parse this PDF
          </h2>
          <p className="text-[15px] text-[#7A1330] max-w-xl mx-auto leading-relaxed">
            Docling could not extract readable structure from this document. Please upload an uncorrupted or clearer PDF from your Paper Bank to generate its Summary.
          </p>
          <div className="pt-2">
            <Link
              href="/bank"
              className="btn-prism-ghost min-h-[42px] px-5 py-2 text-[14px] inline-flex items-center gap-2"
            >
              <PrismIcon name="folder_open" size={16} />
              <span>Return to Paper Bank</span>
            </Link>
          </div>
        </div>
      ) : resultLoading && !result ? (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center text-[15px] text-[#4A5468]">
          Loading Summary...
        </div>
      ) : !result ? (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center">
          <p className="font-editorial text-2xl font-semibold text-[#161B26] mb-2">
            Analysis is still processing or not started
          </p>
          <p className="text-[15px] text-[#4A5468] mb-6">
            {regenStep || "Click below to generate the Summary immediately."}
          </p>
          <button
            type="button"
            disabled={regenerating}
            onClick={handleRegenerate}
            className="btn-prism min-h-[46px] px-7 py-2.5 text-[14px] cursor-pointer"
          >
            {regenerating ? "Synthesizing..." : "Generate Summary"}
          </button>
        </div>
      ) : compDoc ? (
        <>
          <div className="bg-gradient-to-br from-[#FEF9E7] to-[#FFFFFF] border border-[#F6DF98] rounded-[24px] sm:rounded-[28px] p-5 sm:p-7 md:p-8">
            <p className="text-[13px] font-semibold text-[#925305] mb-2">Executive Takeaway</p>
            <MathMarkdown content={compDoc.executive_takeaway} className="text-[#161B26]" />
          </div>

          <div className="sticky top-[74px] sm:top-[88px] z-20 glass-surface rounded-2xl sm:rounded-3xl p-2 sm:p-2.5 flex flex-nowrap sm:flex-wrap overflow-x-auto no-scrollbar gap-2">
            {compDoc.sections.map((sec, idx) => {
              const active = activeOrder === sec.order;
              const facet = prismSpectrum.getFacetByIndex(idx);
              return (
                <a
                  key={sec.order}
                  data-testid={`comprehension-outline-btn-${sec.order}`}
                  href={`#comp-section-${sec.order}`}
                  onClick={() => setSelectedOutline({ paperId, order: sec.order })}
                  className="min-h-[38px] px-3.5 sm:px-4 py-2 rounded-full text-[13px] font-semibold transition-all inline-flex items-center gap-2 whitespace-nowrap shrink-0"
                  style={
                    active
                      ? { backgroundColor: facet.textOnSoft, color: "#FFFFFF" }
                      : { backgroundColor: "#FAF9F6", color: "#4A5468" }
                  }
                >
                  <span>
                    {sec.order}. {sec.title}
                  </span>
                </a>
              );
            })}
          </div>

          <div className="space-y-5 sm:space-y-6">
            {compDoc.sections.map((sec, idx) => {
              const facet = prismSpectrum.getFacetByIndex(idx);
              return (
                <section
                  key={sec.order}
                  data-testid="comprehension-section-card"
                  id={`comp-section-${sec.order}`}
                  className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-5 sm:p-7 md:p-9 scroll-mt-36 sm:scroll-mt-40"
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
                      <p className="text-[13px] font-semibold mb-3" style={{ color: facet.textOnSoft }}>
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
                      {sec.figure_ids.map((fid) => (
                        <PaperFigureCard
                          key={fid}
                          paperId={paper.id}
                          figureId={fid}
                          figure={figuresById.get(fid)}
                        />
                      ))}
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

      {notesOpen && (
        <NotesDrawer paperId={paper.id} isOpen={notesOpen} onClose={() => setNotesOpen(false)} />
      )}
    </div>
  );
}