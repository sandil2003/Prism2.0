"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import type { FutureDirection, ResearchGap } from "@/lib/api";
import { useAnalysisResult, usePaper } from "@/lib/api/hooks";
import { usePaperContext } from "@/lib/context/PaperContext";
import EmptyPaperState from "@/components/ui/EmptyPaperState";
import PrismIcon from "@/components/ui/PrismIcon";

function getConfidenceLabel(level?: string) {
  if (
    level === "Directly suggested by the authors" ||
    level === "Directly suggested by authors"
  ) {
    return "Author-Stated";
  }
  if (level === "Strongly supported by later literature") {
    return "Literature-Supported";
  }
  return "Research Hypothesis";
}

interface FutureWorkViewProps {
  paperId: string;
}

export default function FutureWorkView({ paperId }: FutureWorkViewProps) {
  const { papers, selectedPaperId, selectPaper } = usePaperContext();
  const cachedPaper = useMemo(() => papers.find((p) => p.id === paperId) ?? null, [papers, paperId]);
  const { data: paper, isLoading: paperLoading } = usePaper(paperId, cachedPaper);
  const { data: analysisResult, isLoading: resultLoading } = useAnalysisResult(paperId);

  const [activeTab, setActiveTab] = useState<"all" | "author" | "inferred" | "external">("all");

  useEffect(() => {
    if (paperId && paperId !== selectedPaperId) {
      selectPaper(paperId);
    }
  }, [paperId, selectedPaperId, selectPaper]);

  const related = analysisResult?.related_research;
  const authorGaps: ResearchGap[] = related?.author_stated_gaps || [];
  const inferredGaps: ResearchGap[] = related?.prism_inferred_gaps || [];
  const futureDirections: FutureDirection[] = useMemo(
    () => related?.future_directions || [],
    [related?.future_directions]
  );

  const filteredDirections = useMemo(
    () =>
      futureDirections.filter((d) => {
        if (activeTab === "all") return true;
        if (activeTab === "author")
          return d.source_type === "author_stated" || d.confidence_level?.includes("authors");
        if (activeTab === "inferred")
          return d.source_type === "inferred" || d.confidence_level?.includes("literature");
        if (activeTab === "external")
          return d.source_type === "external_literature" || d.confidence_level?.includes("hypothesis");
        return true;
      }),
    [futureDirections, activeTab]
  );

  if (paperLoading && !paper) {
    return (
      <div className="max-w-5xl mx-auto px-4 sm:px-10 py-8 sm:py-12 text-[15px] text-[#4A5468]">
        Loading research gaps &amp; future work...
      </div>
    );
  }

  if (!paper) {
    return (
      <EmptyPaperState
        pageName="Future Work & Gaps"
        description="Select a paper from your Paper Bank to inspect limitations, open problems, and future research directions."
      />
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-10 py-6 md:py-12 font-sans space-y-6 md:space-y-8">
      <header>
        <div className="flex flex-wrap items-center justify-between gap-4 mb-4">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-[#FDF1F5] border border-[#F3C4D3] text-[13px] font-semibold text-[#931338]">
            <span className="w-2 h-2 rounded-full bg-[#BF1E4B]" />
            <span>
              Ruby Horizon · {paper.venue || "Academic Paper"} · {paper.publication_year || "Paper"}
            </span>
          </div>

          <Link
            href={`/papers/${paper.id}/citations`}
            className="btn-prism-ghost min-h-[40px] text-[13px] px-4 py-2 inline-flex items-center gap-1.5"
          >
            <PrismIcon name="account_tree" size={16} />
            <span>View Citation Lineage</span>
          </Link>
        </div>

        <h1 className="font-editorial text-2xl sm:text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15] mb-2.5">
          Future Work &amp; Research Gaps
        </h1>
        <p className="text-[15px] text-[#4A5468] max-w-3xl leading-relaxed">
          Limitations, open questions, and follow-up directions extracted from{" "}
          <strong className="text-[#161B26] font-semibold">{paper.title}</strong>.
        </p>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        <div className="bg-white p-6 rounded-3xl border border-[#B6EBD0]">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[13px] font-semibold text-[#0A5C36]">Author-Stated Gaps</span>
            <span className="font-editorial text-2xl font-semibold text-[#161B26]">
              {authorGaps.length}
            </span>
          </div>
          <p className="text-[14px] text-[#4A5468] leading-relaxed">
            Limitations explicitly noted by the paper&apos;s authors.
          </p>
        </div>

        <div className="bg-white p-6 rounded-3xl border border-[#B6E2EF]">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[13px] font-semibold text-[#14667D]">Inferred Gaps</span>
            <span className="font-editorial text-2xl font-semibold text-[#161B26]">
              {inferredGaps.length}
            </span>
          </div>
          <p className="text-[14px] text-[#4A5468] leading-relaxed">
            Evaluation boundaries, scaling trade-offs, and dataset assumptions.
          </p>
        </div>

        <div className="bg-white p-6 rounded-3xl border border-[#F3C4D3]">
          <div className="flex items-center justify-between mb-2">
            <span className="text-[13px] font-semibold text-[#931338]">Future Directions</span>
            <span className="font-editorial text-2xl font-semibold text-[#BF1E4B]">
              {futureDirections.length}
            </span>
          </div>
          <p className="text-[14px] text-[#4A5468] leading-relaxed">
            Actionable follow-up experiments and open hypotheses.
          </p>
        </div>
      </div>

      <div className="flex overflow-x-auto no-scrollbar sm:inline-flex items-center gap-1.5 p-1.5 bg-white border border-[#E8E6DF] rounded-2xl sm:rounded-full max-w-full">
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
            className={`min-h-[38px] text-[13px] font-semibold px-4 py-1.5 rounded-full whitespace-nowrap shrink-0 transition-colors cursor-pointer ${
              activeTab === tab.key
                ? "bg-[#BF1E4B] text-white"
                : "text-[#4A5468] hover:text-[#161B26]"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {resultLoading && !analysisResult ? (
        <div className="space-y-4 animate-pulse">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-40 bg-white border border-[#E8E6DF] rounded-[28px]" />
          ))}
        </div>
      ) : filteredDirections.length === 0 ? (
        <div className="bg-white border border-[#E8E6DF] rounded-[28px] p-12 text-center">
          <h3 className="font-editorial text-xl font-semibold text-[#161B26]">
            No matching research directions
          </h3>
          <p className="text-[14px] text-[#4A5468] mt-1.5">
            Select &quot;All&quot; to inspect all extracted research directions.
          </p>
        </div>
      ) : (
        <div className="space-y-6">
          {filteredDirections.map((dir, idx) => (
            <div key={idx} className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-5 sm:p-7 md:p-9">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-3 text-[13px]">
                <span className="px-3.5 py-1 rounded-full bg-[#FDF1F5] border border-[#F3C4D3] text-[#931338] font-semibold">
                  Direction {idx + 1} · {getConfidenceLabel(dir.confidence_level ?? undefined)}
                </span>
                {dir.target_gap && (
                  <span className="text-[#4A5468] font-medium">Target: {dir.target_gap}</span>
                )}
              </div>

              <h2 className="font-editorial text-2xl font-semibold text-[#161B26] mb-2.5 leading-snug">
                {dir.title}
              </h2>

              <p className="text-[15px] text-[#4A5468] leading-[1.7] mb-6">{dir.description}</p>

              {dir.proposed_research_question && (
                <div className="bg-[#FEF9E7] border border-[#F6DF98] rounded-2xl p-5 mb-6">
                  <span className="text-[13px] font-semibold text-[#925305] block mb-1.5">
                    Proposed Research Question
                  </span>
                  <p className="font-editorial text-lg text-[#161B26] leading-relaxed">
                    &ldquo;{dir.proposed_research_question}&rdquo;
                  </p>
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-5">
                <div className="p-4 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF]">
                  <h4 className="text-[13px] font-semibold text-[#161B26] mb-1.5">
                    Connection to Paper
                  </h4>
                  <p className="text-[14px] text-[#4A5468] leading-relaxed">
                    {dir.connection_to_paper || "Motivated by structural assumptions in the paper."}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-[#EDFBF3]/70 border border-[#B6EBD0]">
                  <h4 className="text-[13px] font-semibold text-[#0A5C36] mb-1.5">
                    Suggested Approach
                  </h4>
                  <p className="text-[14px] text-[#161B26] leading-relaxed">
                    {dir.suggested_approach || "Benchmark scalable approximations against baselines."}
                  </p>
                </div>

                <div className="p-4 rounded-2xl bg-[#ECF8FC]/70 border border-[#B6E2EF]">
                  <h4 className="text-[13px] font-semibold text-[#14667D] mb-1.5">
                    Potential Impact
                  </h4>
                  <p className="text-[14px] text-[#161B26] leading-relaxed">
                    {dir.potential_impact || dir.potential_contribution}
                  </p>
                </div>
              </div>

              {dir.supporting_evidence && (
                <div className="text-[14px] text-[#4A5468] pt-4 border-t border-[#E8E6DF]">
                  <strong className="text-[#161B26]">Evidence Precedents: </strong>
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