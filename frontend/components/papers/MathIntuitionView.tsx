"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import type { EquationAnalysis } from "@/lib/api";
import { useAnalysisResult, usePaper } from "@/lib/api/hooks";
import { usePaperContext } from "@/lib/context/PaperContext";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import EmptyPaperState from "@/components/ui/EmptyPaperState";
import MathFormula from "@/components/ui/MathFormula";
import PrismIcon from "@/components/ui/PrismIcon";

const DEFAULT_EQUATIONS: EquationAnalysis[] = [
  {
    equation_id: "eq_1",
    equation_number: "Eq. 1",
    latex: "\\text{Attention}(Q, K, V) = \\text{softmax}\\left(\\frac{QK^T}{\\sqrt{d_k}}\\right)V",
    meaning:
      "Computes self-attention as a scaled dot-product compatibility weighted combination of value vectors.",
    variables: [
      {
        symbol: "Q",
        meaning: "Query Matrix (n × d_k)",
        role_or_impact: "Represents what current tokens look for across the sequence.",
      },
      {
        symbol: "K",
        meaning: "Key Matrix (m × d_k)",
        role_or_impact: "Represents features other tokens advertise.",
      },
      {
        symbol: "V",
        meaning: "Value Matrix (m × d_v)",
        role_or_impact: "Contains the semantic vectors aggregated into the output.",
      },
      {
        symbol: "d_k",
        meaning: "Key dimensionality",
        role_or_impact: "Square-root scaling keeps dot-product variance controlled.",
      },
    ],
    what_it_calculates: "Computes parallel associative lookups across every token pair simultaneously.",
    why_used: "Replaces sequential recurrences with direct constant-path routing.",
    mathematical_intuition:
      "Matches queries against keys like an associative database and averages values by similarity.",
    parameter_effects: "Dividing by √d_k prevents softmax saturation when dimensionality is large.",
    methodology_connection: "Core layer behind both encoder and decoder self-attention.",
  },
];

const ATTENTION_MATRIX: Record<string, Record<string, number>> = {
  it: { animal: 0.64, street: 0.12, tired: 0.14, The: 0.04, cross: 0.06 },
  animal: { animal: 0.45, The: 0.35, tired: 0.1, cross: 0.1 },
  tired: { animal: 0.48, it: 0.32, was: 0.12, tired: 0.08 },
  cross: { street: 0.52, animal: 0.3, The: 0.18 },
};

function getHeatmapStyle(val: number) {
  if (val >= 0.5) return { backgroundColor: "#BF1E4B", color: "#FFFFFF", fontWeight: 700 };
  if (val >= 0.4) return { backgroundColor: "#D89617", color: "#FFFFFF", fontWeight: 700 };
  if (val >= 0.25) return { backgroundColor: "#1EB36E", color: "#FFFFFF", fontWeight: 600 };
  if (val >= 0.12) return { backgroundColor: "#ECF8FC", color: "#14667D", fontWeight: 600 };
  return { backgroundColor: "#FAF9F6", color: "#4A5468", fontWeight: 500 };
}

function softmaxCurveY(x: number): number {
  const z = (x - 140) / 48;
  return Number((120 - 95 * Math.exp(-z * z)).toFixed(2));
}

const SOFTMAX_CURVE_PATH = Array.from({ length: 61 }, (_, i) => {
  const x = 20 + i * 4;
  return `${i === 0 ? "M" : "L"} ${x},${softmaxCurveY(x)}`;
}).join(" ");

interface MathIntuitionViewProps {
  paperId: string;
}

export default function MathIntuitionView({ paperId }: MathIntuitionViewProps) {
  const { papers, selectedPaperId, selectPaper } = usePaperContext();
  const cachedPaper = useMemo(() => papers.find((p) => p.id === paperId) ?? null, [papers, paperId]);
  const { data: paper, isLoading: paperLoading } = usePaper(paperId, cachedPaper);
  const { data: analysisResult, isLoading: resultLoading } = useAnalysisResult(paperId);

  const [eqSelection, setEqSelection] = useState<{ paperId: string; index: number }>({
    paperId,
    index: 0,
  });
  const [hoveredVarState, setHoveredVarState] = useState<{
    paperId: string;
    eqIndex: number;
    symbol: string | null;
  }>({
    paperId,
    eqIndex: 0,
    symbol: null,
  });
  const [scaleFactor, setScaleFactor] = useState(8);
  const [hoveredCell, setHoveredCell] = useState<{
    query: string;
    key: string;
    weight: number;
  } | null>(null);

  useEffect(() => {
    if (paperId && paperId !== selectedPaperId) {
      selectPaper(paperId);
    }
  }, [paperId, selectedPaperId, selectPaper]);

  if (paperLoading && !paper) {
    return (
      <div className="max-w-6xl mx-auto px-6 sm:px-10 py-12 text-[15px] text-[#4A5468]">
        Loading mathematical intuition...
      </div>
    );
  }

  if (!paper) {
    return (
      <EmptyPaperState
        pageName="Mathematical Intuition"
        description="Select a paper from your Paper Bank to inspect its equations, symbol definitions, and interactive visual models."
      />
    );
  }

  const mathData = analysisResult?.math_visuals;
  const equations = mathData?.equations?.length ? mathData.equations : DEFAULT_EQUATIONS;
  const activeEqIndex =
    eqSelection.paperId === paperId && eqSelection.index < equations.length
      ? eqSelection.index
      : 0;
  const hoveredVar =
    hoveredVarState.paperId === paperId && hoveredVarState.eqIndex === activeEqIndex
      ? hoveredVarState.symbol
      : null;
  const currentEquation = equations[activeEqIndex] || equations[0];

  const markerX = Math.max(24, Math.min(256, 140 + (8 - scaleFactor) * 14));
  const markerY = softmaxCurveY(markerX);
  const markerFill = scaleFactor === 8 ? "#1EB36E" : scaleFactor < 8 ? "#BF1E4B" : "#D89617";

  return (
    <div className="max-w-6xl mx-auto px-6 sm:px-10 py-10 md:py-12 font-sans space-y-8">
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
            <span>Back to Comprehension Doc</span>
          </Link>
        </div>

        <h1 className="font-editorial text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15] mb-2.5">
          Mathematical Intuition
        </h1>
        <p className="text-[15px] text-[#4A5468] max-w-3xl leading-relaxed">
          Equation walkthroughs and symbol breakdowns for{" "}
          <strong className="text-[#161B26] font-semibold">{paper.title}</strong>.
        </p>
      </header>

      {mathData?.overall_mathematical_intuition && (
        <div className="bg-gradient-to-br from-[#EDFBF3] to-[#FFFFFF] border border-[#B6EBD0] rounded-[28px] p-6 md:p-7">
          <h3 className="text-[13px] font-semibold text-[#0A5C36] mb-2">Core Mathematical Overview</h3>
          <p className="text-[15px] text-[#161B26] leading-[1.7]">
            {mathData.overall_mathematical_intuition}
          </p>
        </div>
      )}

      {resultLoading && !analysisResult ? (
        <div className="h-64 bg-white border border-[#E8E6DF] rounded-[28px] animate-pulse" />
      ) : (
        <div className="space-y-8">
          <section className="bg-white border border-[#E8E6DF] rounded-[30px] p-7 md:p-9">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-7 pb-5 border-b border-[#E8E6DF]">
              <div>
                <h2 className="font-editorial text-2xl font-semibold text-[#161B26]">
                  Equation Deep Dive
                </h2>
                <p className="text-[14px] text-[#4A5468] mt-0.5">
                  Inspect symbol roles, derivations, and parameter effects.
                </p>
              </div>

              {equations.length > 1 && (
                <div className="flex flex-wrap items-center gap-1.5 bg-[#FAF9F6] border border-[#E8E6DF] p-1.5 rounded-full">
                  {equations.map((eq, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => {
                        setEqSelection({ paperId, index: idx });
                        setHoveredVarState({ paperId, eqIndex: idx, symbol: null });
                      }}
                      className={`min-h-[38px] text-[13px] font-semibold px-4 py-1.5 rounded-full transition-colors cursor-pointer ${
                        activeEqIndex === idx
                          ? "bg-[#0F7E4A] text-white"
                          : "text-[#4A5468] hover:text-[#161B26]"
                      }`}
                    >
                      {eq.equation_number || `Eq. ${idx + 1}`}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl p-7 text-center mb-7 overflow-x-auto">
              <div className="text-xl md:text-2xl text-[#161B26] inline-block py-2 px-4">
                <MathFormula math={currentEquation.latex} block={true} />
              </div>
              <p className="text-[14px] text-[#4A5468] mt-3 max-w-2xl mx-auto">
                {currentEquation.meaning}
              </p>
            </div>

            <div className="mb-7">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-[14px] font-semibold text-[#161B26]">Key Variables</h3>
                <span className="text-[13px] text-[#6E788C] font-mono">
                  {currentEquation.variables?.length || 0} symbols
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                {currentEquation.variables?.map((v, idx) => {
                  const isHovered = hoveredVar === v.symbol;
                  const facet = prismSpectrum.getFacetByIndex(idx);
                  return (
                    <div
                      key={idx}
                      onMouseEnter={() =>
                        setHoveredVarState({ paperId, eqIndex: activeEqIndex, symbol: v.symbol })
                      }
                      onMouseLeave={() =>
                        setHoveredVarState({ paperId, eqIndex: activeEqIndex, symbol: null })
                      }
                      onClick={() =>
                        setHoveredVarState((prev) => ({
                          paperId,
                          eqIndex: activeEqIndex,
                          symbol:
                            prev.paperId === paperId &&
                            prev.eqIndex === activeEqIndex &&
                            prev.symbol === v.symbol
                              ? null
                              : v.symbol,
                        }))
                      }
                      className="p-5 rounded-2xl border transition-all cursor-pointer"
                      style={{
                        backgroundColor: isHovered ? facet.softWash : "#FFFFFF",
                        borderColor: isHovered ? facet.borderTint : "#E8E6DF",
                      }}
                    >
                      <div className="flex items-center justify-between mb-2.5">
                        <span
                          className="font-mono text-[15px] font-bold px-2.5 py-1 rounded-xl border"
                          style={{
                            backgroundColor: facet.softWash,
                            borderColor: facet.borderTint,
                            color: facet.textOnSoft,
                          }}
                        >
                          {v.symbol}
                        </span>
                      </div>
                      <h5 className="text-[14px] font-semibold text-[#161B26] mb-1">{v.meaning}</h5>
                      <p className="text-[13px] text-[#4A5468] leading-relaxed">{v.role_or_impact}</p>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-5 border-t border-[#E8E6DF]">
              <div className="p-5 rounded-2xl bg-[#EDFBF3]/70 border border-[#B6EBD0]">
                <h4 className="text-[13px] font-semibold text-[#0A5C36] mb-2">
                  Plain-English Intuition
                </h4>
                <p className="text-[15px] text-[#161B26] leading-[1.68]">
                  {currentEquation.mathematical_intuition}
                </p>
              </div>

              <div className="p-5 rounded-2xl bg-[#ECF8FC]/70 border border-[#B6E2EF]">
                <h4 className="text-[13px] font-semibold text-[#14667D] mb-2">What It Computes</h4>
                <p className="text-[15px] text-[#161B26] leading-[1.68] mb-2.5">
                  {currentEquation.what_it_calculates}
                </p>
                <p className="text-[13px] text-[#4A5468] leading-relaxed">
                  <strong className="text-[#161B26]">Parameters:</strong>{" "}
                  {currentEquation.parameter_effects}
                </p>
              </div>
            </div>
          </section>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 bg-white border border-[#E8E6DF] rounded-[28px] p-7 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4 pb-4 border-b border-[#E8E6DF]">
                  <h3 className="font-editorial text-xl font-semibold text-[#161B26]">
                    Spectral Attention Weight Matrix
                  </h3>
                  <span className="text-[13px] text-[#6E788C]">Hover or tap cell to inspect</span>
                </div>

                <p className="text-[14px] text-[#4A5468] leading-relaxed mb-5">
                  Query-Key affinities after softmax:{" "}
                  <strong className="text-[#161B26] font-mono">&quot;it&quot;</strong> routes 64% of
                  its attention weight to{" "}
                  <strong className="text-[#BF1E4B] font-mono">&quot;animal&quot;</strong>.
                </p>

                <div className="overflow-x-auto pb-2">
                  <div className="min-w-[420px]">
                    <div className="grid grid-cols-6 gap-1.5 text-center text-[13px] font-mono mb-2.5 text-[#4A5468]">
                      <div className="text-left font-bold text-[#161B26]">Q \ K</div>
                      <div>The</div>
                      <div className="font-bold text-[#BF1E4B]">animal</div>
                      <div>street</div>
                      <div>tired</div>
                      <div>cross</div>
                    </div>

                    {["it", "animal", "tired", "cross"].map((qToken) => (
                      <div
                        key={qToken}
                        className="grid grid-cols-6 gap-1.5 mb-1.5 items-center font-mono text-[13px]"
                      >
                        <div className="font-bold text-left text-[#161B26] truncate pr-1">
                          {qToken}
                        </div>
                        {["The", "animal", "street", "tired", "cross"].map((kToken) => {
                          const val = ATTENTION_MATRIX[qToken]?.[kToken] || 0.05;
                          const isSelected =
                            hoveredCell?.query === qToken && hoveredCell?.key === kToken;
                          return (
                            <button
                              key={kToken}
                              type="button"
                              aria-label={`Attention from ${qToken} to ${kToken}: ${(val * 100).toFixed(0)}%`}
                              onMouseEnter={() =>
                                setHoveredCell({ query: qToken, key: kToken, weight: val })
                              }
                              onMouseLeave={() => setHoveredCell(null)}
                              onFocus={() =>
                                setHoveredCell({ query: qToken, key: kToken, weight: val })
                              }
                              onClick={() =>
                                setHoveredCell((prev) =>
                                  prev?.query === qToken && prev?.key === kToken
                                    ? null
                                    : { query: qToken, key: kToken, weight: val }
                                )
                              }
                              style={getHeatmapStyle(val)}
                              className={`h-10 rounded-xl flex items-center justify-center cursor-pointer transition-transform hover:scale-[1.03] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#161B26] ${
                                isSelected ? "ring-2 ring-[#161B26]" : ""
                              }`}
                            >
                              {(val * 100).toFixed(0)}%
                            </button>
                          );
                        })}
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-5 p-4 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] text-[#4A5468]">
                {hoveredCell ? (
                  <span>
                    <strong className="text-[#161B26]">&quot;{hoveredCell.query}&quot;</strong> →{" "}
                    <strong className="text-[#161B26]">&quot;{hoveredCell.key}&quot;</strong>:{" "}
                    <span className="font-mono font-bold text-[#BF1E4B]">
                      {(hoveredCell.weight * 100).toFixed(1)}%
                    </span>
                  </span>
                ) : (
                  <span>Hover or select any cell to inspect its attention weight.</span>
                )}
              </div>
            </div>

            <div className="lg:col-span-5 bg-white border border-[#E8E6DF] rounded-[28px] p-7 flex flex-col justify-between">
              <div>
                <div className="mb-4 pb-4 border-b border-[#E8E6DF]">
                  <h3 className="font-editorial text-xl font-semibold text-[#161B26]">
                    Softmax Scaling Factor
                  </h3>
                </div>

                <p className="text-[14px] text-[#4A5468] leading-relaxed mb-5">
                  Scaling dot products by{" "}
                  <strong className="font-mono text-[#161B26]">√d_k</strong> keeps inputs inside the
                  bright active gradient zone.
                </p>

                <div className="bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl p-5 mb-5 flex flex-col items-center">
                  <svg viewBox="0 0 280 150" className="w-full h-36">
                    <defs>
                      <linearGradient id="emeraldCurve" x1="0%" y1="0%" x2="100%" y2="0%">
                        <stop offset="0%" stopColor="#248FAD" />
                        <stop offset="50%" stopColor="#1EB36E" />
                        <stop offset="100%" stopColor="#F6BE32" />
                      </linearGradient>
                    </defs>
                    <line x1="20" y1="120" x2="260" y2="120" stroke="#E8E6DF" strokeWidth="1.5" />
                    <line
                      x1="140"
                      y1="10"
                      x2="140"
                      y2="120"
                      stroke="#CFCBC0"
                      strokeWidth="1"
                      strokeDasharray="4,4"
                    />
                    <path
                      d={SOFTMAX_CURVE_PATH}
                      fill="none"
                      stroke="url(#emeraldCurve)"
                      strokeWidth="3"
                    />
                    <circle
                      data-testid="softmax-curve-marker"
                      cx={markerX}
                      cy={markerY}
                      r="7"
                      fill={markerFill}
                      stroke="#FFFFFF"
                      strokeWidth="2.5"
                    />
                    <text
                      x="140"
                      y="140"
                      textAnchor="middle"
                      fontSize="12"
                      fill="#4A5468"
                      fontFamily="monospace"
                    >
                      x = 0 (Mean Dot Product)
                    </text>
                  </svg>
                </div>

                <div className="space-y-3">
                  <div className="flex justify-between items-center text-[14px]">
                    <label htmlFor="softmax-scale-slider" className="font-semibold text-[#161B26]">
                      Scaling (√d_k):
                    </label>
                    <span className="font-mono font-bold text-[#0A5C36] bg-[#EDFBF3] border border-[#B6EBD0] px-3 py-1 rounded-full">
                      {scaleFactor}
                    </span>
                  </div>
                  <input
                    id="softmax-scale-slider"
                    aria-label="Softmax scaling factor"
                    type="range"
                    min="1"
                    max="16"
                    value={scaleFactor}
                    onChange={(e) => setScaleFactor(Number(e.target.value))}
                    className="w-full h-2 bg-[#E8E6DF] rounded-lg appearance-none cursor-pointer accent-[#1EB36E]"
                  />
                </div>
              </div>

              <div className="mt-5 text-[14px] text-[#4A5468] border-t border-[#E8E6DF] pt-4 leading-relaxed">
                {scaleFactor === 8
                  ? "Optimal scaling: keeps variance near 1.0 and prevents gradient saturation."
                  : scaleFactor < 8
                  ? "Under-scaled: large dot products saturate softmax gradients."
                  : "Over-scaled: dampens attention sharpness toward uniform weights."}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}