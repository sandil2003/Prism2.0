"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useAnalysisResult, usePaper } from "@/lib/api/hooks";
import { usePaperContext } from "@/lib/context/PaperContext";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import EmptyPaperState from "@/components/ui/EmptyPaperState";
import MathFormula from "@/components/ui/MathFormula";
import PrismIcon from "@/components/ui/PrismIcon";

const MAX_DISPLAYED_EQUATIONS = 10;

interface MathIntuitionViewProps {
  paperId: string;
}

export default function MathIntuitionView({ paperId }: MathIntuitionViewProps) {
  const { papers, selectedPaperId, selectPaper } = usePaperContext();
  const cachedPaper = useMemo(() => papers.find((p) => p.id === paperId) ?? null, [papers, paperId]);
  const { data: paper, isLoading: paperLoading } = usePaper(paperId, cachedPaper);
  const { data: analysisResult, isLoading: resultLoading } = useAnalysisResult(paperId);

  const [hoveredVar, setHoveredVar] = useState<string | null>(null);

  useEffect(() => {
    if (paperId && paperId !== selectedPaperId) {
      selectPaper(paperId);
    }
  }, [paperId, selectedPaperId, selectPaper]);

  if (paperLoading && !paper) {
    return (
      <div className="max-w-6xl mx-auto px-4 sm:px-10 py-8 sm:py-12 text-[15px] text-[#4A5468]">
        Loading mathematical intuition...
      </div>
    );
  }

  if (!paper) {
    return (
      <EmptyPaperState
        pageName="Mathematical Intuition"
        description="Select a paper from your Paper Bank to inspect its equations, symbol definitions, and visual models."
      />
    );
  }

  const mathData = analysisResult?.math_visuals;
  const equations = (mathData?.equations ?? []).slice(0, MAX_DISPLAYED_EQUATIONS);
  const visualizations = (mathData?.visualizations ?? []).filter((v) => Boolean(v.svg_content));
  const isParseFailed = paper.status === "FAILED";

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-10 py-6 md:py-12 font-sans space-y-6 md:space-y-8">
      <header>
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#EDFBF3] border border-[#B6EBD0] text-[13px] font-semibold text-[#0A5C36]">
            <span className="w-2 h-2 rounded-full bg-[#1EB36E]" />
            <span>
              Emerald Facet · {paper.venue || "Research Paper"} · {paper.publication_year || "Paper"}
            </span>
          </div>

          <Link
            href={`/papers/${paper.id}/summary`}
            className="btn-prism-ghost min-h-[40px] text-[13px] px-4 py-2 inline-flex items-center gap-1.5"
          >
            <PrismIcon name="arrow_back" size={16} />
            <span>Back to Summary</span>
          </Link>
        </div>

        <h1 className="font-editorial text-2xl sm:text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15] mb-2.5">
          Mathematical Intuition
        </h1>
        <p className="text-[15px] text-[#4A5468] max-w-3xl leading-relaxed">
          Equation walkthroughs and symbol breakdowns for{" "}
          <strong className="text-[#161B26] font-semibold">{paper.title}</strong>.
        </p>
      </header>

      {isParseFailed ? (
        <div
          data-testid="math-docling-error"
          className="bg-[#FDF1F4] border border-[#F5C2CF] rounded-[28px] p-8 md:p-10 text-center space-y-3"
        >
          <div className="w-12 h-12 mx-auto rounded-2xl bg-white border border-[#F5C2CF] flex items-center justify-center text-[#BF1E4B]">
            <PrismIcon name="error" size={22} />
          </div>
          <h2 className="font-editorial text-2xl font-semibold text-[#9B163B]">
            Unable to extract equations from this PDF
          </h2>
          <p className="text-[15px] text-[#7A1330] max-w-xl mx-auto leading-relaxed">
            Docling failed to parse this document, so mathematical formulas could not be extracted. Please try uploading a valid or clearer PDF from your Paper Bank.
          </p>
          <div className="pt-2 flex flex-wrap items-center justify-center gap-3">
            <Link
              href="/bank"
              className="btn-prism-ghost min-h-[42px] px-5 py-2 text-[14px] inline-flex items-center gap-2"
            >
              <PrismIcon name="folder_open" size={16} />
              <span>Go to Paper Bank</span>
            </Link>
            <Link
              href={`/papers/${paper.id}/summary`}
              className="btn-prism min-h-[42px] px-5 py-2 text-[14px] inline-flex items-center gap-2"
            >
              <span>Back to Summary</span>
            </Link>
          </div>
        </div>
      ) : (
        <>
          {mathData?.overall_mathematical_intuition && (
            <div className="bg-gradient-to-br from-[#EDFBF3] to-[#FFFFFF] border border-[#B6EBD0] rounded-[28px] p-6 md:p-7">
              <h3 className="text-[13px] font-semibold text-[#0A5C36] mb-2">
                Core Mathematical Overview
              </h3>
              <p className="text-[15px] text-[#161B26] leading-[1.7]">
                {mathData.overall_mathematical_intuition}
              </p>
            </div>
          )}

          {resultLoading && !analysisResult ? (
            <div className="space-y-4 animate-pulse">
              <div className="h-56 bg-white border border-[#E8E6DF] rounded-[28px]" />
              <div className="h-56 bg-white border border-[#E8E6DF] rounded-[28px]" />
            </div>
          ) : equations.length === 0 ? (
            <div
              data-testid="math-no-equations"
              className="bg-white border border-[#E8E6DF] rounded-[28px] p-10 text-center space-y-3"
            >
              <div className="w-12 h-12 mx-auto rounded-2xl bg-[#EDFBF3] border border-[#B6EBD0] flex items-center justify-center text-[#0F7E4A]">
                <PrismIcon name="calculate" size={22} />
              </div>
              <h2 className="font-editorial text-2xl font-semibold text-[#161B26]">
                No mathematical equations detected
              </h2>
              <p className="text-[15px] text-[#4A5468] max-w-xl mx-auto leading-relaxed">
                Docling did not detect standalone equations in this document (or background math enrichment is still finishing). Check back shortly or explore the Summary.
              </p>
            </div>
          ) : (
            <div className="space-y-7">
              <div className="bg-white border border-[#E8E6DF] rounded-[24px] p-4 md:p-5 flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-2.5">
                  <span className="text-[14px] font-semibold text-[#161B26]">
                    Analyzed Equations
                  </span>
                  <span
                    data-testid="equations-count"
                    className="text-[12px] font-mono font-semibold px-2.5 py-0.5 rounded-full bg-[#EDFBF3] border border-[#B6EBD0] text-[#0A5C36]"
                  >
                    {equations.length} / {MAX_DISPLAYED_EQUATIONS} max
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-1.5">
                  {equations.map((eq, idx) => (
                    <a
                      key={eq.equation_id || idx}
                      href={`#equation-${idx + 1}`}
                      className="min-h-[34px] px-3 py-1 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[12px] font-mono font-semibold text-[#161B26] hover:border-[#1EB36E] hover:bg-[#EDFBF3] transition-colors inline-flex items-center"
                    >
                      {eq.equation_number || `Eq. ${idx + 1}`}
                    </a>
                  ))}
                </div>
              </div>

              {equations.map((eq, eqIdx) => {
                const eqFacet = prismSpectrum.getFacetByIndex(eqIdx);
                return (
                  <section
                    key={eq.equation_id || eqIdx}
                    id={`equation-${eqIdx + 1}`}
                    data-testid="equation-analysis-card"
                    className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[30px] p-5 sm:p-7 md:p-9 scroll-mt-24 sm:scroll-mt-28 space-y-5 sm:space-y-6"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#E8E6DF]">
                      <div className="flex items-center gap-3">
                        <span
                          className="font-mono text-[13px] font-bold px-3.5 py-1.5 rounded-full border"
                          style={{
                            backgroundColor: eqFacet.softWash,
                            borderColor: eqFacet.borderTint,
                            color: eqFacet.textOnSoft,
                          }}
                        >
                          {eq.equation_number || `Eq. ${eqIdx + 1}`}
                        </span>
                        <h2 className="font-editorial text-xl md:text-2xl font-semibold text-[#161B26]">
                          {eq.meaning}
                        </h2>
                      </div>
                    </div>

                    <div className="bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl p-4 sm:p-6 text-center overflow-x-auto">
                      <div className="text-lg sm:text-xl md:text-2xl text-[#161B26] inline-block max-w-full py-1 px-2 sm:px-3">
                        <MathFormula math={eq.latex} block={true} />
                      </div>
                    </div>

                    {eq.variables && eq.variables.length > 0 && (
                      <div>
                        <div className="flex items-center justify-between mb-3.5">
                          <h3 className="text-[14px] font-semibold text-[#161B26]">Key Variables</h3>
                          <span className="text-[13px] text-[#6E788C] font-mono">
                            {eq.variables.length} symbols
                          </span>
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                          {eq.variables.map((v, vIdx) => {
                            const varKey = `${eqIdx}-${v.symbol}-${vIdx}`;
                            const isHovered = hoveredVar === varKey;
                            const facet = prismSpectrum.getFacetByIndex(vIdx);
                            return (
                              <div
                                key={varKey}
                                onMouseEnter={() => setHoveredVar(varKey)}
                                onMouseLeave={() => setHoveredVar(null)}
                                onClick={() => setHoveredVar(varKey)}
                                className="p-4 rounded-2xl border transition-all cursor-pointer"
                                style={{
                                  backgroundColor: isHovered ? facet.softWash : "#FFFFFF",
                                  borderColor: isHovered ? facet.borderTint : "#E8E6DF",
                                }}
                              >
                                <div className="mb-2">
                                  <span
                                    className="font-mono text-[14px] font-bold px-2.5 py-1 rounded-xl border inline-block"
                                    style={{
                                      backgroundColor: facet.softWash,
                                      borderColor: facet.borderTint,
                                      color: facet.textOnSoft,
                                    }}
                                  >
                                    {v.symbol}
                                  </span>
                                </div>
                                <h4 className="text-[14px] font-semibold text-[#161B26] mb-1">
                                  {v.meaning}
                                </h4>
                                <p className="text-[13px] text-[#4A5468] leading-relaxed">
                                  {v.role_or_impact}
                                </p>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-4 border-t border-[#E8E6DF]">
                      <div className="p-5 rounded-2xl bg-[#EDFBF3]/70 border border-[#B6EBD0] space-y-2.5">
                        <h4 className="text-[13px] font-semibold text-[#0A5C36]">
                          Plain-English Intuition
                        </h4>
                        <p className="text-[15px] text-[#161B26] leading-[1.68]">
                          {eq.mathematical_intuition}
                        </p>
                        {eq.why_used && (
                          <p className="text-[13px] text-[#4A5468] leading-relaxed">
                            <strong className="text-[#161B26]">Why Used:</strong> {eq.why_used}
                          </p>
                        )}
                      </div>

                      <div className="p-5 rounded-2xl bg-[#ECF8FC]/70 border border-[#B6E2EF] space-y-2.5">
                        <h4 className="text-[13px] font-semibold text-[#14667D]">
                          What It Computes
                        </h4>
                        <p className="text-[15px] text-[#161B26] leading-[1.68]">
                          {eq.what_it_calculates}
                        </p>
                        {eq.parameter_effects && (
                          <p className="text-[13px] text-[#4A5468] leading-relaxed">
                            <strong className="text-[#161B26]">Parameters:</strong>{" "}
                            {eq.parameter_effects}
                          </p>
                        )}
                        {eq.methodology_connection && (
                          <p className="text-[13px] text-[#4A5468] leading-relaxed">
                            <strong className="text-[#161B26]">Methodology Link:</strong>{" "}
                            {eq.methodology_connection}
                          </p>
                        )}
                      </div>
                    </div>
                  </section>
                );
              })}
            </div>
          )}

          {visualizations.length > 0 && (
            <section
              data-testid="math-visualizations-section"
              className="space-y-4 pt-2"
            >
              <div>
                <h2 className="font-editorial text-2xl font-semibold text-[#161B26]">
                  Generated Visual Intuition
                </h2>
                <p className="text-[14px] text-[#4A5468]">
                  Function plots and conceptual diagrams rendered directly by the Math Agent&apos;s Graph Generator tool.
                </p>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {visualizations.map((vis, vIdx) => (
                  <div
                    key={vis.id || vIdx}
                    className="bg-white border border-[#E8E6DF] rounded-[28px] p-6 flex flex-col gap-4"
                  >
                    <div className="flex items-center justify-between gap-3">
                      <h3 className="font-editorial text-xl font-semibold text-[#161B26]">
                        {vis.title}
                      </h3>
                      <span className="text-[11px] font-mono uppercase px-2.5 py-1 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[#4A5468]">
                        {vis.type}
                      </span>
                    </div>

                    <div
                      className="w-full rounded-2xl overflow-hidden border border-[#E8E6DF] bg-[#0f172a] [&_svg]:w-full [&_svg]:h-auto"
                      dangerouslySetInnerHTML={{ __html: vis.svg_content || "" }}
                    />

                    {vis.description && (
                      <p className="text-[14px] text-[#4A5468] leading-relaxed">
                        {vis.description}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
