"use client";

import Link from "next/link";

export default function Dashboard() {
  const recentPapers = [
    {
      id: "1",
      title: "Attention Is All You Need",
      authors: "Vaswani et al.",
      category: "TRANSFORMERS & NLP",
      abstract:
        "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks. We propose the Transformer, based solely on attention mechanisms.",
      tag: "Self-Attention",
      time: "2h ago",
      icon: "bolt",
    },
    {
      id: "2",
      title: "Emergent Architectures in Multi-Agent Topologies",
      authors: "Park, O'Hanlon, et al.",
      category: "MULTI-AGENT SYSTEMS",
      abstract:
        "Analyzing collective reasoning pathways when specialized LLM agents collaborate on mathematical decomposition and cross-disciplinary knowledge synthesis.",
      tag: "Topology",
      time: "5h ago",
      icon: "hub",
    },
    {
      id: "3",
      title: "Semantic Drift in High-Dimensional Vector Spaces",
      authors: "Chen, Lin, & Sutherland",
      category: "REPRESENTATION LEARNING",
      abstract:
        "An exploration of manifold deformation and topological consistency across high-dimensional latent representations in continuous embedding manifolds.",
      tag: "Vector Spaces",
      time: "1d ago",
      icon: "waves",
    },
  ];

  return (
    <div className="max-w-7xl mx-auto px-6 md:px-10 py-8 md:py-10 font-sans">
      {/* Top Header & System Summary Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mb-10">
        {/* Left Column: Heading & Metrics */}
        <div className="lg:col-span-7 flex flex-col justify-between">
          <div>
            <h1 className="text-3xl md:text-[38px] font-serif font-bold text-[#0e1626] tracking-tight leading-[1.15] mb-2.5">
              Insights Hub
            </h1>
            <p className="text-[15px] font-serif text-[#4b5563] leading-relaxed mb-6">
              Your active research ecosystem. Synthesizing complex papers into intuitive models and structured knowledge.
            </p>
          </div>

          {/* Metric Stats Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
            {/* Metric 1 */}
            <div className="bg-white p-5 rounded-xl border border-gray-200/90 shadow-sm flex flex-col justify-between">
              <p className="text-[11px] font-semibold text-gray-500 uppercase tracking-wider mb-2">
                Papers Analyzed
              </p>
              <div className="flex items-baseline justify-between">
                <span className="text-3xl font-serif font-bold text-[#0e1626]">
                  1,204
                </span>
                <span className="text-[12px] text-emerald-700 bg-emerald-50 border border-emerald-200/60 px-2 py-0.5 rounded-full font-medium flex items-center gap-0.5">
                  <span className="material-symbols-outlined text-[14px]">arrow_upward</span>
                  12%
                </span>
              </div>
            </div>

            {/* Metric 2 */}
            <div className="bg-white p-5 rounded-xl border border-gray-200/90 shadow-sm flex flex-col justify-between">
              <p className="text-[11px] font-semibold text-gray-500 uppercase tracking-wider mb-2">
                Insights Generated
              </p>
              <div className="flex items-baseline justify-between">
                <span className="text-3xl font-serif font-bold text-[#0e1626]">
                  8,432
                </span>
                <span className="text-[11px] text-gray-400 font-mono">
                  +124 today
                </span>
              </div>
            </div>
          </div>

          {/* Metric 3: Hours Saved Banner */}
          <div className="bg-white p-5 rounded-xl border border-gray-200/90 shadow-sm flex items-center justify-between relative overflow-hidden">
            <div>
              <p className="text-[11px] font-semibold text-gray-500 uppercase tracking-wider mb-1.5">
                Research Hours Saved
              </p>
              <div className="flex items-baseline gap-2">
                <span className="text-3xl font-serif font-bold text-[#0e1626]">
                  340.5
                </span>
                <span className="text-[14px] text-[#4b5563] font-medium">
                  hours
                </span>
              </div>
            </div>
            <div className="w-12 h-12 rounded-xl bg-gray-50 border border-gray-200/80 flex items-center justify-center text-[#192231]">
              <span className="material-symbols-outlined text-[24px]">schedule</span>
            </div>
          </div>
        </div>

        {/* Right Column: Multi-Agent Pipeline Status Card */}
        <div className="lg:col-span-5 bg-white border border-gray-200/90 rounded-xl p-6 shadow-sm flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <span className="text-[12px] font-semibold text-[#0e1626] tracking-wide uppercase font-serif">
              Active Agent Pipeline
            </span>
            <div className="flex items-center gap-1.5 text-[11px] font-medium text-emerald-700 bg-emerald-50 px-2.5 py-0.5 rounded-full border border-emerald-200/80">
              <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
              <span>Multiagent Online</span>
            </div>
          </div>

          {/* Agent Flow Timeline */}
          <div className="space-y-3.5 my-2">
            <div className="flex items-start gap-3 p-3 rounded-lg bg-[#f7f9fb] border border-gray-200/80">
              <div className="w-7 h-7 rounded-md bg-white border border-gray-200 flex items-center justify-center text-gray-800 shrink-0">
                <span className="material-symbols-outlined text-[16px]">description</span>
              </div>
              <div className="flex-grow">
                <div className="flex justify-between items-center">
                  <span className="text-[13px] font-semibold text-[#111827]">Parser & Chunker</span>
                  <span className="text-[11px] text-gray-500 font-mono">PyMuPDF</span>
                </div>
                <p className="text-[12px] text-gray-500 leading-tight">Extracts LaTeX formulas, tables, and section hierarchies.</p>
              </div>
            </div>

            <div className="flex items-start gap-3 p-3 rounded-lg bg-[#f7f9fb] border border-gray-200/80">
              <div className="w-7 h-7 rounded-md bg-white border border-gray-200 flex items-center justify-center text-gray-800 shrink-0">
                <span className="material-symbols-outlined text-[16px]">calculate</span>
              </div>
              <div className="flex-grow">
                <div className="flex justify-between items-center">
                  <span className="text-[13px] font-semibold text-[#111827]">Mathematical Intuition</span>
                  <span className="text-[11px] text-gray-500 font-mono">SymPy + LLM</span>
                </div>
                <p className="text-[12px] text-gray-500 leading-tight">Decodes variables, parameter dynamics, and interactive graphs.</p>
              </div>
            </div>

            <div className="flex items-start gap-3 p-3 rounded-lg bg-[#f7f9fb] border border-gray-200/80">
              <div className="w-7 h-7 rounded-md bg-white border border-gray-200 flex items-center justify-center text-gray-800 shrink-0">
                <span className="material-symbols-outlined text-[16px]">account_tree</span>
              </div>
              <div className="flex-grow">
                <div className="flex justify-between items-center">
                  <span className="text-[13px] font-semibold text-[#111827]">Citation & Gaps Synthesizer</span>
                  <span className="text-[11px] text-gray-500 font-mono">Semantic Scholar</span>
                </div>
                <p className="text-[12px] text-gray-500 leading-tight">Maps prior lineage and identifies unaddressed research gaps.</p>
              </div>
            </div>
          </div>

          <div className="pt-3 border-t border-gray-100 flex items-center justify-between text-[12px] text-gray-500">
            <span>Orchestrator: <strong className="text-gray-800 font-medium">Async Pipeline Worker</strong></span>
            <span className="font-mono text-gray-400">v2.0</span>
          </div>
        </div>
      </div>

      {/* Recent Explorations / Library Grid */}
      <div className="pt-8 border-t border-gray-200/80">
        <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 mb-6">
          <div>
            <h2 className="text-2xl md:text-[26px] font-serif font-bold text-[#0e1626] tracking-tight mb-1">
              Recent Explorations
            </h2>
            <p className="text-[14px] font-serif text-[#6b7280]">
              Curated insights and synthesized knowledge from your active library.
            </p>
          </div>
          <Link
            href="#"
            className="text-[13px] font-medium text-gray-700 hover:text-[#111827] flex items-center gap-1 transition-colors hover:underline"
          >
            <span>View All Papers</span>
            <span className="material-symbols-outlined text-[16px]">arrow_forward</span>
          </Link>
        </div>

        {/* Papers Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {recentPapers.map((paper) => (
            <Link
              href={`/papers/${paper.id}`}
              key={paper.id}
              className="group block h-full"
            >
              <div className="bg-white border border-gray-200/90 rounded-xl overflow-hidden shadow-sm hover:shadow-md hover:border-gray-300 transition-all h-full flex flex-col">
                {/* Visual Header Banner */}
                <div className="h-44 bg-[#f4f5f7] border-b border-gray-200/80 relative flex items-center justify-center text-[#192231] group-hover:bg-[#eef1f5] transition-colors">
                  <div className="absolute top-3.5 left-3.5 bg-white/95 px-2.5 py-0.5 rounded-md text-[10px] font-bold tracking-wider uppercase border border-gray-200/80 text-gray-700 shadow-2xs">
                    {paper.category}
                  </div>
                  <span className="material-symbols-outlined text-[48px] text-gray-400 group-hover:text-gray-700 group-hover:scale-105 transition-all">
                    {paper.icon}
                  </span>
                </div>

                {/* Content */}
                <div className="p-5 flex-grow flex flex-col">
                  <h3 className="text-[17px] font-serif font-bold text-[#0e1626] mb-2 group-hover:text-blue-900 transition-colors line-clamp-2 leading-snug">
                    {paper.title}
                  </h3>
                  <p className="text-[13px] text-[#4b5563] mb-5 line-clamp-3 leading-relaxed flex-grow">
                    {paper.abstract}
                  </p>

                  {/* Card Footer */}
                  <div className="flex justify-between items-center pt-3 border-t border-gray-100 mt-auto">
                    <span className="px-2.5 py-0.5 bg-gray-100 rounded-md text-[11px] font-medium text-gray-700 border border-gray-200/80">
                      {paper.tag}
                    </span>
                    <span className="text-[12px] text-gray-400 font-mono">
                      {paper.time}
                    </span>
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
