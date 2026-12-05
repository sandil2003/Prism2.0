"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePaperContext } from "@/lib/context/PaperContext";
import { fetchAnalysisResults, FullAnalysisResult, EquationAnalysis } from "@/lib/api";
import EmptyPaperState from "@/components/ui/EmptyPaperState";
import MathFormula from "@/components/ui/MathFormula";

export default function IntuitionPage() {
  const { selectedPaper } = usePaperContext();
  const [analysisResult, setAnalysisResult] = useState<FullAnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeEqIndex, setActiveEqIndex] = useState(0);
  const [hoveredVar, setHoveredVar] = useState<string | null>(null);

  const [scaleFactor, setScaleFactor] = useState(8);
  const [hoveredCell, setHoveredCell] = useState<{ query: string; key: string; weight: number } | null>(null);

  useEffect(() => {
    let isMounted = true;
    const timer = setTimeout(() => {
      if (!selectedPaper) {
        if (isMounted) {
          setAnalysisResult(null);
          setLoading(false);
        }
        return;
      }
      setLoading(true);
      fetchAnalysisResults(selectedPaper.id)
        .then((res) => {
          if (isMounted) {
            setAnalysisResult(res);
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
        pageName="Mathematical Intuition"
        description="Select a paper from your Paper Bank to inspect its equations, symbol definitions, and interactive visual models."
      />
    );
  }

  const mathData = analysisResult?.math_visuals;
  const equations: EquationAnalysis[] = mathData?.equations || [
    {
      equation_id: "eq_1",
      equation_number: "Eq. 1",
      latex: "\\text{Attention}(Q, K, V) = \\text{softmax}\\left(\\frac{QK^T}{\\sqrt{d_k}}\\right)V",
      meaning: "Computes self-attention as a scaled dot-product compatibility weighted combination of value vectors.",
      variables: [
        { symbol: "Q", meaning: "Query Matrix (n × d_k)", role_or_impact: "Represents what current tokens look for across the sequence." },
        { symbol: "K", meaning: "Key Matrix (m × d_k)", role_or_impact: "Represents features other tokens advertise." },
        { symbol: "V", meaning: "Value Matrix (m × d_v)", role_or_impact: "Contains the semantic vectors aggregated into the output." },
        { symbol: "d_k", meaning: "Key dimensionality", role_or_impact: "Square-root scaling keeps dot-product variance controlled." },
      ],
      what_it_calculates: "Computes parallel associative lookups across every token pair simultaneously.",
      why_used: "Replaces sequential recurrences with direct constant-path routing.",
      mathematical_intuition: "Matches queries against keys like an associative database and averages values by similarity.",
      parameter_effects: "Dividing by √d_k prevents softmax saturation when dimensionality is large.",
      methodology_connection: "Core layer behind both encoder and decoder self-attention.",
    },
  ];

  const currentEquation = equations[activeEqIndex] || equations[0];

  const attentionMatrix: Record<string, Record<string, number>> = {
    it: { animal: 0.64, street: 0.12, tired: 0.14, The: 0.04, cross: 0.06 },
    animal: { animal: 0.45, The: 0.35, tired: 0.10, cross: 0.10 },
    tired: { animal: 0.48, it: 0.32, was: 0.12, tired: 0.08 },
    cross: { street: 0.52, animal: 0.30, The: 0.18 },
  };

  return (
    <div className="max-w-6xl mx-auto px-6 md:px-10 py-8 md:py-10 font-sans">
      <header className="mb-8">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
          <div className="flex items-center gap-2 text-xs font-mono text-[#646873]">
            <span>{selectedPaper.venue || "Research Paper"}</span>
            <span>·</span>
            <span>{selectedPaper.publication_year || "Paper"}</span>
          </div>

          <Link
            href="/summary"
            className="text-xs font-semibold text-[#646873] hover:text-[#171717] bg-white border border-[#E5E7EB] px-3.5 py-1.5 rounded-full transition-colors inline-flex items-center gap-1"
          >
            <span className="material-symbols-outlined text-[15px]">arrow_back</span>
            <span>Back to Comprehension Doc</span>
          </Link>
        </div>

        <h1 className="font-display text-2xl md:text-3xl font-bold text-[#171717] tracking-tight mb-2">
          Mathematical Intuition
        </h1>
        <p className="text-sm text-[#646873] max-w-3xl leading-relaxed">
          Equation walkthroughs and symbol breakdowns for <strong className="text-[#171717] font-semibold">{selectedPaper.title}</strong>.
        </p>
      </header>

      {mathData?.overall_mathematical_intuition && (
        <div className="bg-white border border-[#E5E7EB] border-l-2 border-l-[#F05A28] rounded-2xl p-5 mb-8">
          <h3 className="text-[11px] font-bold text-[#F05A28] uppercase tracking-wider mb-1">
            Core Mathematical Overview
          </h3>
          <p className="text-sm text-[#171717] leading-relaxed">
            {mathData.overall_mathematical_intuition}
          </p>
        </div>
      )}

      {loading ? (
        <div className="h-64 bg-white border border-[#E5E7EB] rounded-2xl animate-pulse" />
      ) : (
        <div className="space-y-8">
          {/* Equation Deep Dive */}
          <section className="bg-white border border-[#E5E7EB] rounded-2xl p-6 md:p-8">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-6 pb-4 border-b border-[#E5E7EB]">
              <div>
                <h2 className="font-display text-lg font-bold text-[#171717]">
                  Equation Deep Dive
                </h2>
                <p className="text-xs text-[#646873]">
                  Inspect symbol roles, derivations, and parameter effects.
                </p>
              </div>

              {equations.length > 1 && (
                <div className="flex items-center gap-1 bg-[#F7F8FA] border border-[#E5E7EB] p-1 rounded-full">
                  {equations.map((eq, idx) => (
                    <button
                      key={idx}
                      type="button"
                      onClick={() => {
                        setActiveEqIndex(idx);
                        setHoveredVar(null);
                      }}
                      className={`text-xs font-medium px-3.5 py-1 rounded-full transition-colors cursor-pointer ${
                        activeEqIndex === idx
                          ? "bg-[#F05A28] text-white font-semibold"
                          : "text-[#646873] hover:text-[#171717]"
                      }`}
                    >
                      {eq.equation_number || `Eq. ${idx + 1}`}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl p-6 text-center mb-6 overflow-x-auto">
              <div className="text-xl md:text-2xl text-[#171717] inline-block py-2 px-4">
                <MathFormula math={currentEquation.latex} block={true} />
              </div>
              <p className="text-xs text-[#646873] font-mono mt-3">
                {currentEquation.meaning}
              </p>
            </div>

            <div className="mb-6">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-xs font-bold text-[#9CA3AF] uppercase tracking-wider">
                  Key Variables
                </h3>
                <span className="text-[11px] text-[#9CA3AF] font-mono">
                  {currentEquation.variables?.length || 0} symbols
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                {currentEquation.variables?.map((v, idx) => {
                  const isHovered = hoveredVar === v.symbol;
                  return (
                    <div
                      key={idx}
                      onMouseEnter={() => setHoveredVar(v.symbol)}
                      onMouseLeave={() => setHoveredVar(null)}
                      onClick={() => setHoveredVar(v.symbol)}
                      className={`p-3.5 rounded-xl border transition-colors cursor-pointer ${
                        isHovered
                          ? "bg-[#FFF1EB]/60 border-[#F05A28]/40"
                          : "bg-white border-[#E5E7EB] hover:border-[#9CA3AF]"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1.5">
                        <span className="font-mono text-sm font-bold text-[#171717] bg-[#F7F8FA] px-2 py-0.5 rounded border border-[#E5E7EB]">
                          {v.symbol}
                        </span>
                      </div>
                      <h5 className="text-xs font-semibold text-[#171717] mb-1 line-clamp-1">
                        {v.meaning}
                      </h5>
                      <p className="text-[11px] text-[#646873] leading-snug">
                        {v.role_or_impact}
                      </p>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5 pt-4 border-t border-[#E5E7EB]">
              <div className="p-4 rounded-xl bg-[#F7F8FA] border border-[#E5E7EB]">
                <h4 className="text-xs font-bold text-[#171717] uppercase tracking-wider mb-1.5">
                  Plain-English Intuition
                </h4>
                <p className="text-sm text-[#646873] leading-relaxed">
                  {currentEquation.mathematical_intuition}
                </p>
              </div>

              <div className="p-4 rounded-xl bg-[#F7F8FA] border border-[#E5E7EB]">
                <h4 className="text-xs font-bold text-[#171717] uppercase tracking-wider mb-1.5">
                  What It Computes
                </h4>
                <p className="text-sm text-[#646873] leading-relaxed mb-2">
                  {currentEquation.what_it_calculates}
                </p>
                <p className="text-xs text-[#9CA3AF] leading-relaxed">
                  <strong className="text-[#646873]">Parameters:</strong> {currentEquation.parameter_effects}
                </p>
              </div>
            </div>
          </section>

          {/* Interactive Models */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 bg-white border border-[#E5E7EB] rounded-2xl p-6 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4 pb-3 border-b border-[#E5E7EB]">
                  <h3 className="font-display text-base font-bold text-[#171717]">
                    Attention Weight Matrix
                  </h3>
                  <span className="text-[11px] text-[#9CA3AF] font-mono">Hover cell to inspect</span>
                </div>

                <p className="text-xs text-[#646873] leading-relaxed mb-4">
                  Query-Key affinities after softmax: <strong className="text-[#171717] font-mono">&quot;it&quot;</strong> routes 64% of its attention weight to <strong className="text-[#F05A28] font-mono">&quot;animal&quot;</strong>.
                </p>

                <div className="overflow-x-auto pb-2">
                  <div className="min-w-[400px]">
                    <div className="grid grid-cols-6 gap-1 text-center text-xs font-mono mb-2 text-[#646873]">
                      <div className="text-left font-bold text-[#171717]">Q \ K</div>
                      <div>The</div>
                      <div className="font-bold text-[#F05A28]">animal</div>
                      <div>street</div>
                      <div>tired</div>
                      <div>cross</div>
                    </div>

                    {["it", "animal", "tired", "cross"].map((qToken) => (
                      <div key={qToken} className="grid grid-cols-6 gap-1 mb-1 items-center font-mono text-xs">
                        <div className="font-bold text-left text-[#171717] truncate pr-1">
                          {qToken}
                        </div>
                        {["The", "animal", "street", "tired", "cross"].map((kToken) => {
                          const val = attentionMatrix[qToken]?.[kToken] || 0.05;
                          const isHigh = val > 0.4;
                          const isMed = val > 0.15 && !isHigh;

                          return (
                            <div
                              key={kToken}
                              onMouseEnter={() => setHoveredCell({ query: qToken, key: kToken, weight: val })}
                              onMouseLeave={() => setHoveredCell(null)}
                              className={`h-9 rounded-lg flex items-center justify-center cursor-pointer transition-colors ${
                                isHigh
                                  ? "bg-[#F05A28] text-white font-bold"
                                  : isMed
                                  ? "bg-[#FFF1EB] text-[#F05A28] font-semibold"
                                  : "bg-[#F7F8FA] text-[#646873] hover:bg-[#E5E7EB]/60"
                              }`}
                            >
                              {(val * 100).toFixed(0)}%
                            </div>
                          );
                        })}
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="mt-4 p-3 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs text-[#646873]">
                {hoveredCell ? (
                  <span>
                    <strong className="text-[#171717]">&quot;{hoveredCell.query}&quot;</strong> →{" "}
                    <strong className="text-[#171717]">&quot;{hoveredCell.key}&quot;</strong>:{" "}
                    <span className="font-mono font-bold text-[#F05A28]">
                      {(hoveredCell.weight * 100).toFixed(1)}%
                    </span>
                  </span>
                ) : (
                  <span>Hover over any cell to view attention weight.</span>
                )}
              </div>
            </div>

            <div className="lg:col-span-5 bg-white border border-[#E5E7EB] rounded-2xl p-6 flex flex-col justify-between">
              <div>
                <div className="mb-4 pb-3 border-b border-[#E5E7EB]">
                  <h3 className="font-display text-base font-bold text-[#171717]">
                    Softmax Scaling Factor
                  </h3>
                </div>

                <p className="text-xs text-[#646873] leading-relaxed mb-4">
                  Scaling dot products by <strong className="font-mono text-[#171717]">√d_k</strong> keeps inputs inside the active gradient zone.
                </p>

                <div className="bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl p-4 mb-4 flex flex-col items-center">
                  <svg viewBox="0 0 280 140" className="w-full h-32">
                    <line x1="20" y1="120" x2="260" y2="120" stroke="#E5E7EB" strokeWidth="1.5" />
                    <line x1="140" y1="10" x2="140" y2="120" stroke="#E5E7EB" strokeWidth="1" strokeDasharray="3,3" />
                    <path
                      d="M 20,118 Q 80,115 110,80 T 140,25 T 170,80 T 260,118"
                      fill="none"
                      stroke="#171717"
                      strokeWidth="2.5"
                    />
                    <circle
                      cx={140 + (12 - scaleFactor) * 8}
                      cy={scaleFactor >= 8 ? 28 : 110}
                      r="6"
                      fill={scaleFactor >= 8 ? "#F05A28" : "#646873"}
                      stroke="#FFFFFF"
                      strokeWidth="2"
                    />
                    <text x="140" y="135" textAnchor="middle" fontSize="9" fill="#9CA3AF" fontFamily="monospace">
                      x = 0 (Mean Dot Product)
                    </text>
                  </svg>
                </div>

                <div className="space-y-2">
                  <div className="flex justify-between items-center text-xs">
                    <span className="font-semibold text-[#171717]">Scaling (√d_k):</span>
                    <span className="font-mono font-bold text-[#171717] bg-[#F7F8FA] border border-[#E5E7EB] px-2 py-0.5 rounded">
                      {scaleFactor}
                    </span>
                  </div>
                  <input
                    type="range"
                    min="1"
                    max="16"
                    value={scaleFactor}
                    onChange={(e) => setScaleFactor(Number(e.target.value))}
                    className="w-full h-1.5 bg-[#E5E7EB] rounded-lg appearance-none cursor-pointer accent-[#F05A28]"
                  />
                </div>
              </div>

              <div className="mt-4 text-xs text-[#646873] border-t border-[#E5E7EB] pt-3">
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
