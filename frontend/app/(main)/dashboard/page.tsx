"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { bankApi, projectApi, type FolderTreeResponse, type ResearchProject } from "@/lib/api";
import { useAuth } from "@/lib/context/AuthContext";
import { usePaperContext } from "@/lib/context/PaperContext";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import UploadPaperModal from "@/components/ui/UploadPaperModal";

export default function DashboardOverview() {
  const router = useRouter();
  const { profile, user } = useAuth();
  const { papers, selectPaper, isLoading } = usePaperContext();

  const [tree, setTree] = useState<FolderTreeResponse>({ topics: [], unfiled_count: 0 });
  const [projects, setProjects] = useState<ResearchProject[]>([]);
  const [uploadOpen, setUploadOpen] = useState(false);

  useEffect(() => {
    bankApi.getFolderTree().then(setTree).catch(() => null);
    projectApi.list().then(setProjects).catch(() => null);
  }, [papers.length]);

  const kpis = [
    {
      label: "Papers in Bank",
      value: papers.length,
      href: "/bank",
      action: "Open Bank",
      facet: prismSpectrum.getFacet("ruby"),
    },
    {
      label: "Topic Folders",
      value: tree.topics.length,
      href: "/bank",
      action: "Organize",
      facet: prismSpectrum.getFacet("gold"),
    },
    {
      label: "Research Projects",
      value: projects.length,
      href: "/projects",
      action: "Manage",
      facet: prismSpectrum.getFacet("emerald"),
    },
    {
      label: "Reading Profile",
      value: profile?.academic_level || "Default",
      href: "/settings",
      action: "Calibrate",
      facet: prismSpectrum.getFacet("cerulean"),
      isText: true,
    },
  ];

  return (
    <div className="max-w-7xl mx-auto px-6 sm:px-10 lg:px-12 py-10 md:py-12 font-sans space-y-10">
      {/* Editorial Hero Greeting with Soft Prism Caustic Wash */}
      <div className="relative overflow-hidden rounded-[32px] p-8 md:p-10 bg-white border border-[#E8E6DF] shadow-xs flex flex-col lg:flex-row lg:items-center justify-between gap-8">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -right-12 w-80 h-80 rounded-full blur-3xl opacity-35"
          style={{ background: "radial-gradient(circle, #F6BE32 0%, transparent 70%)" }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 left-1/3 w-80 h-80 rounded-full blur-3xl opacity-25"
          style={{ background: "radial-gradient(circle, #38B6D8 0%, transparent 70%)" }}
        />

        <div className="relative z-10">
          <div className="inline-flex items-center gap-2.5 px-3.5 py-1.5 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[13px] font-medium text-[#4A5468] mb-4">
            <span className="w-2 h-2 rounded-full bg-[#1EB36E]" />
            <span>
              {profile
                ? `${profile.academic_level} · ${profile.math_comfort_level} Math`
                : "Personalized Research Studio"}
            </span>
          </div>

          <h1 className="font-editorial text-3xl md:text-[42px] font-semibold text-[#161B26] leading-[1.12] mb-3">
            Welcome back, {user?.name || "Researcher"}
          </h1>
          <p className="text-[16px] text-[#4A5468] max-w-2xl leading-[1.65]">
            Upload a paper to unfold it into a clear 4–5 section comprehension guide, organize it inside your Paper Bank, and link references across projects.
          </p>
        </div>

        <div className="relative z-10 flex flex-wrap items-center gap-3.5 shrink-0">
          <Link
            href="/bank"
            className="btn-prism-ghost min-h-[46px] px-6 py-2.5 text-[14px] inline-flex items-center"
          >
            Browse Paper Bank
          </Link>
          <button
            type="button"
            onClick={() => setUploadOpen(true)}
            className="btn-prism min-h-[46px] px-7 py-2.5 text-[14px] flex items-center gap-2 cursor-pointer"
          >
            <span>Upload Paper</span>
            <span className="material-symbols-outlined text-[18px]">arrow_outward</span>
          </button>
        </div>
      </div>

      {/* Four Facet-Crowned KPI Folios */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {kpis.map((item) => (
          <div
            key={item.label}
            className="relative overflow-hidden bg-white p-6 md:p-7 rounded-3xl border border-[#E8E6DF] flex flex-col justify-between gap-4 transition-transform hover:-translate-y-0.5"
          >
            <div
              className="absolute top-0 inset-x-0 h-[4px]"
              style={{ background: item.facet.gradient }}
            />
            <p className="text-[13px] font-semibold text-[#4A5468] pt-1">{item.label}</p>
            <div className="flex items-baseline justify-between gap-3">
              <span
                className={`font-editorial font-semibold text-[#161B26] ${
                  item.isText ? "text-2xl" : "text-4xl"
                }`}
              >
                {item.value}
              </span>
              <Link
                href={item.href}
                className="text-[13px] font-semibold hover:underline"
                style={{ color: item.facet.base }}
              >
                {item.action} →
              </Link>
            </div>
          </div>
        ))}
      </div>

      {/* Recent Research Papers */}
      <div className="bg-white border border-[#E8E6DF] rounded-[30px] p-7 md:p-9">
        <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
          <div>
            <h2 className="font-editorial text-2xl font-semibold text-[#161B26]">
              Recent Research Papers
            </h2>
            <p className="text-[14px] text-[#4A5468] mt-0.5">
              Continue reading or jump straight into equations.
            </p>
          </div>
          <Link
            href="/bank"
            className="min-h-[40px] px-4 py-2 rounded-full bg-[#FAF9F6] border border-[#E8E6DF] text-[13px] font-semibold text-[#161B26] hover:bg-[#FDF1F5] hover:border-[#F3C4D3] transition-colors inline-flex items-center"
          >
            View all in Paper Bank →
          </Link>
        </div>

        {isLoading ? (
          <p className="text-[15px] text-[#4A5468] py-10 text-center">Loading papers...</p>
        ) : papers.length === 0 ? (
          <div className="py-14 px-6 text-center bg-[#FAF9F6] rounded-3xl border border-dashed border-[#E8E6DF]">
            <p className="font-editorial text-xl font-semibold text-[#161B26] mb-2">
              Your Paper Bank is waiting
            </p>
            <p className="text-[15px] text-[#4A5468] mb-6 max-w-md mx-auto">
              Upload your first PDF or import directly from arXiv or DOI to begin.
            </p>
            <button
              type="button"
              onClick={() => setUploadOpen(true)}
              className="btn-prism min-h-[46px] px-7 py-2.5 text-[14px] cursor-pointer"
            >
              Upload First Paper
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {papers.slice(0, 6).map((paper, idx) => {
              const facet = prismSpectrum.getFacetByIndex(idx);
              return (
                <div
                  key={paper.id}
                  className="p-6 rounded-3xl border border-[#E8E6DF] bg-[#FAF9F6]/65 hover:bg-white transition-all flex flex-col justify-between gap-5"
                >
                  <div>
                    <div className="flex items-center justify-between gap-3 mb-3">
                      <span
                        className="px-3 py-1 rounded-full text-[13px] font-mono font-medium"
                        style={{
                          backgroundColor: facet.softWash,
                          color: facet.textOnSoft,
                        }}
                      >
                        {paper.publication_year || "PDF"} · {paper.page_count}p
                      </span>
                      <span className="text-[13px] font-medium text-[#4A5468]">
                        {paper.status || "READY"}
                      </span>
                    </div>

                    <h3 className="font-editorial text-xl font-semibold text-[#161B26] line-clamp-2 leading-snug mb-2">
                      {paper.title}
                    </h3>
                    <p className="text-[14px] text-[#4A5468] truncate">
                      {paper.authors?.join(", ") || "Unknown Authors"}
                    </p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2.5 pt-4 border-t border-[#E8E6DF]">
                    <button
                      type="button"
                      onClick={() => {
                        selectPaper(paper.id);
                        router.push("/summary");
                      }}
                      className="flex-1 min-h-[42px] px-4 py-2 rounded-full bg-[#161B26] hover:bg-[#BF1E4B] text-white text-[13px] font-semibold transition-colors cursor-pointer"
                    >
                      Open 4–5 Section Doc
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        selectPaper(paper.id);
                        router.push("/intuition");
                      }}
                      className="min-h-[42px] px-4 py-2 rounded-full bg-[#EDFBF3] border border-[#B6EBD0] text-[13px] font-semibold text-[#0A5C36] hover:bg-[#DCF7E8] transition-colors cursor-pointer"
                    >
                      Math Intuition
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <UploadPaperModal isOpen={uploadOpen} onClose={() => setUploadOpen(false)} />
    </div>
  );
}
