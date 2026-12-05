"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePaperContext } from "@/lib/context/PaperContext";
import { fetchAnalysisResults, FullAnalysisResult, FutureDirection, ResearchGap } from "@/lib/api";
import EmptyPaperState from "@/components/ui/EmptyPaperState";

export default function FutureWorkPage() {
  const { selectedPaper } = usePaperContext();
  const [analysisResult, setAnalysisResult] = useState<FullAnalysisResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<"all" | "author" | "inferred" | "external">("all");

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
        pageName="Future Work & Gaps"
        description="Select a paper from your Paper Bank to inspect limitations, open problems, and future research directions."
      />
    );
  }

  const related = analysisResult?.related_research;
  const authorGaps: ResearchGap[] = related?.author_stated_gaps || [];
  const inferredGaps: ResearchGap[] = related?.prism_inferred_gaps || [];
  const futureDirections: FutureDirection[] = related?.future_directions || [];

  const filteredDirections = futureDirections.filter((d) => {
    if (activeTab === "all") return true;
    if (activeTab === "author") return d.source_type === "author_stated" || d.confidence_level?.includes("authors");
    if (activeTab === "inferred") return d.source_type === "inferred" || d.confidence_level?.includes("literature");
    if (activeTab === "external") return d.source_type === "external_literature" || d.confidence_level?.includes("hypothesis");
    return true;
  });

  const getConfidenceLabel = (level?: string) => {
    if (level === "Directly suggested by the authors" || level === "Directly suggested by authors") {
      return "Author-Stated";
    }
    if (level === "Strongly supported by later literature") {
      return "Literature-Supported";
    }
    return "Research Hypothesis";
  };

  return (
    <div className="max-w-5xl mx-auto px-6 md:px-10 py-8 md:py-10 font-sans">
      <header className="mb-8">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-2">
          <div className="flex items-center gap-2 text-xs font-mono text-[#646873]">
            <span>{selectedPaper.venue || "Academic Paper"}</span>
            <span>·</span>
            <span>{selectedPaper.publication_year || "Paper"}</span>
          </div>

          <Link
            href="/citation-map"
            className="text-xs font-semibold text-[#646873] hover:text-[#171717] bg-white border border-[#E5E7EB] px-3.5 py-1.5 rounded-full transition-colors inline-flex items-center gap-1"
          >
            <span className="material-symbols-outlined text-[15px]">account_tree</span>
            <span>View Citation Lineage</span>
          </Link>
        </div>

        <h1 className="font-display text-2xl md:text-3xl font-bold text-[#171717] tracking-tight mb-2">
          Future Work &amp; Research Gaps
        </h1>
        <p className="text-sm text-[#646873] max-w-3xl leading-relaxed">
          Limitations, open questions, and follow-up directions extracted from <strong className="text-[#171717] font-semibold">{selectedPaper.title}</strong>.
        </p>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <div className="bg-white p-5 rounded-2xl border border-[#E5E7EB]">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[11px] font-bold text-[#9CA3AF] uppercase tracking-wider">Author-Stated Gaps</span>
            <span className="text-sm font-mono font-bold text-[#171717]">{authorGaps.length}</span>
          </div>
          <p className="text-xs text-[#646873] leading-relaxed">
            Limitations explicitly noted by the paper&apos;s authors.
          </p>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-[#E5E7EB]">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[11px] font-bold text-[#9CA3AF] uppercase tracking-wider">Inferred Gaps</span>
            <span className="text-sm font-mono font-bold text-[#171717]">{inferredGaps.length}</span>
          </div>
          <p className="text-xs text-[#646873] leading-relaxed">
            Evaluation boundaries, scaling trade-offs, and dataset assumptions.
          </p>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-[#E5E7EB]">
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[11px] font-bold text-[#9CA3AF] uppercase tracking-wider">Future Directions</span>
            <span className="text-sm font-mono font-bold text-[#F05A28]">{futureDirections.length}</span>
          </div>
          <p className="text-xs text-[#646873] leading-relaxed">
            Actionable follow-up experiments and open hypotheses.
          </p>
        </div>
      </div>

      {/* Minimal Filter Tabs */}
      <div className="inline-flex flex-wrap items-center gap-1 p-1 bg-white border border-[#E5E7EB] rounded-full mb-6">
        {[
          { key: "all" as const, label: `All (${futureDirections.length})` },
          { key: "author" as const, label: "Author-Stated" },
          { key: "inferred" as const, label: "Inferred Limitations" },
          { key: "external" as const, label: "Hypotheses" },
        ].map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setActiveTab(tab.key)}
            className={`text-xs font-semibold px-4 py-1.5 rounded-full transition-colors cursor-pointer ${
              activeTab === tab.key
                ? "bg-[#F05A28] text-white"
                : "text-[#646873] hover:text-[#171717]"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="space-y-4 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-40 bg-white border border-[#E5E7EB] rounded-2xl" />
          ))}
        </div>
      ) : filteredDirections.length === 0 ? (
        <div className="bg-white border border-[#E5E7EB] rounded-2xl p-12 text-center">
          <h3 className="text-base font-bold text-[#171717]">No matching research directions</h3>
          <p className="text-xs text-[#646873] mt-1">Select &quot;All&quot; to inspect all extracted research directions.</p>
        </div>
      ) : (
        <div className="space-y-5">
          {filteredDirections.map((dir, idx) => (
            <div
              key={idx}
              className="bg-white border border-[#E5E7EB] rounded-2xl p-6 md:p-7"
            >
              <div className="flex flex-wrap items-center justify-between gap-2 mb-3 text-xs font-mono">
                <span className="text-[#F05A28] font-semibold">
                  0{idx + 1} · {getConfidenceLabel(dir.confidence_level ?? undefined)}
                </span>
                {dir.target_gap && (
                  <span className="text-[#646873]">Target: {dir.target_gap}</span>
                )}
              </div>

              <h2 className="font-display text-lg md:text-xl font-bold text-[#171717] mb-2 leading-snug">
                {dir.title}
              </h2>

              <p className="text-sm text-[#646873] leading-relaxed mb-5">
                {dir.description}
              </p>

              {dir.proposed_research_question && (
                <div className="bg-[#FFF1EB]/60 border border-[#F05A28]/20 rounded-xl p-4 mb-5">
                  <span className="text-[11px] font-bold uppercase tracking-wider text-[#F05A28] block mb-1">
                    Proposed Research Question
                  </span>
                  <p className="text-sm text-[#171717] font-medium leading-relaxed">
                    &quot;{dir.proposed_research_question}&quot;
                  </p>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                <div className="p-3.5 rounded-xl bg-[#F7F8FA] border border-[#E5E7EB]">
                  <h4 className="text-[11px] font-bold text-[#171717] uppercase tracking-wider mb-1">
                    Connection to Paper
                  </h4>
                  <p className="text-xs text-[#646873] leading-relaxed">
                    {dir.connection_to_paper || "Motivated by structural assumptions in the paper."}
                  </p>
                </div>

                <div className="p-3.5 rounded-xl bg-[#F7F8FA] border border-[#E5E7EB]">
                  <h4 className="text-[11px] font-bold text-[#171717] uppercase tracking-wider mb-1">
                    Suggested Approach
                  </h4>
                  <p className="text-xs text-[#646873] leading-relaxed">
                    {dir.suggested_approach || "Benchmark scalable approximations against baselines."}
                  </p>
                </div>

                <div className="p-3.5 rounded-xl bg-[#F7F8FA] border border-[#E5E7EB]">
                  <h4 className="text-[11px] font-bold text-[#171717] uppercase tracking-wider mb-1">
                    Potential Impact
                  </h4>
                  <p className="text-xs text-[#646873] leading-relaxed">
                    {dir.potential_impact || dir.potential_contribution}
                  </p>
                </div>
              </div>

              {dir.supporting_evidence && (
                <div className="text-xs text-[#646873] pt-3 border-t border-[#E5E7EB]">
                  <strong className="text-[#171717]">Evidence Precedents: </strong>
                  <span>{dir.supporting_evidence}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
