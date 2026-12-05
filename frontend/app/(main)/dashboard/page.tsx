"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { bankApi, projectApi, type FolderTreeResponse, type ResearchProject } from "@/lib/api";
import { useAuth } from "@/lib/context/AuthContext";
import { usePaperContext } from "@/lib/context/PaperContext";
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

  return (
    <div className="max-w-7xl mx-auto px-6 md:px-10 py-8 md:py-10 font-sans">
      {/* Hero Banner */}
      <div className="bg-white border border-[#E5E7EB] rounded-2xl p-6 md:p-8 mb-8 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div>
          <p className="text-xs font-mono text-[#646873] mb-2">
            Docling + Multimodal Engine
            {profile ? ` · ${profile.academic_level} · ${profile.math_comfort_level}` : ""}
          </p>
          <h1 className="text-2xl md:text-3xl font-bold text-[#171717] mb-1.5">
            Welcome back, {user?.name || "Researcher"}
          </h1>
          <p className="text-sm text-[#646873] max-w-2xl">
            Upload a paper to distill it into a crisp 4–5 section comprehension document, organize it in your manual Paper Bank, and cite across Research Projects.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <Link
            href="/bank"
            className="px-5 py-2.5 rounded-full border border-[#E5E7EB] text-xs font-semibold text-[#171717] hover:bg-[#F7F8FA]"
          >
            Browse Paper Bank
          </Link>
          <button
            type="button"
            onClick={() => setUploadOpen(true)}
            className="btn-primary px-6 py-2.5 text-xs flex items-center gap-1.5 cursor-pointer"
          >
            <span>Upload Paper</span>
            <span className="material-symbols-outlined text-[16px]">arrow_outward</span>
          </button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <div className="bg-white p-5 rounded-2xl border border-[#E5E7EB]">
          <p className="text-[11px] font-bold uppercase tracking-wider text-[#9CA3AF] mb-1.5">Papers in Bank</p>
          <div className="flex items-baseline justify-between">
            <span className="text-3xl font-bold text-[#171717]">{papers.length}</span>
            <Link href="/bank" className="text-xs font-medium text-[#646873] hover:text-[#F05A28]">
              View
            </Link>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-[#E5E7EB]">
          <p className="text-[11px] font-bold uppercase tracking-wider text-[#9CA3AF] mb-1.5">Topic Folders</p>
          <div className="flex items-baseline justify-between">
            <span className="text-3xl font-bold text-[#171717]">{tree.topics.length}</span>
            <Link href="/bank" className="text-xs font-medium text-[#646873] hover:text-[#F05A28]">
              Open Bank
            </Link>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-[#E5E7EB]">
          <p className="text-[11px] font-bold uppercase tracking-wider text-[#9CA3AF] mb-1.5">Research Projects</p>
          <div className="flex items-baseline justify-between">
            <span className="text-3xl font-bold text-[#171717]">{projects.length}</span>
            <Link href="/projects" className="text-xs font-medium text-[#646873] hover:text-[#F05A28]">
              Manage
            </Link>
          </div>
        </div>

        <div className="bg-white p-5 rounded-2xl border border-[#E5E7EB]">
          <p className="text-[11px] font-bold uppercase tracking-wider text-[#9CA3AF] mb-1.5">Active Profile</p>
          <div className="flex items-baseline justify-between">
            <span className="text-lg font-mono font-bold text-[#171717]">
              {profile?.academic_level || "Default"}
            </span>
            <Link href="/settings" className="text-xs font-medium text-[#646873] hover:text-[#F05A28]">
              Calibrate
            </Link>
          </div>
        </div>
      </div>

      {/* Recent Papers */}
      <div className="bg-white border border-[#E5E7EB] rounded-2xl p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-base font-bold text-[#171717]">Recent Research Papers</h2>
          <Link href="/bank" className="text-xs font-semibold text-[#646873] hover:text-[#171717]">
            View all in Paper Bank →
          </Link>
        </div>

        {isLoading ? (
          <p className="text-sm text-[#646873] py-8 text-center">Loading papers...</p>
        ) : papers.length === 0 ? (
          <div className="py-10 text-center bg-[#F7F8FA] rounded-xl border border-dashed border-[#E5E7EB]">
            <p className="text-sm font-semibold text-[#171717] mb-1">Your Paper Bank is empty</p>
            <p className="text-xs text-[#646873] mb-4">Upload your first PDF or import from arXiv / DOI.</p>
            <button
              type="button"
              onClick={() => setUploadOpen(true)}
              className="btn-primary px-5 py-2 text-xs cursor-pointer"
            >
              Upload First Paper
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {papers.slice(0, 6).map((paper) => (
              <div
                key={paper.id}
                className="p-4 rounded-xl border border-[#E5E7EB] hover:border-[#F05A28]/40 transition-all flex flex-col justify-between bg-[#F7F8FA]/40"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="text-[11px] font-mono text-[#9CA3AF]">
                      {paper.publication_year || "PDF"} · {paper.page_count}p
                    </span>
                    <span className="text-[11px] font-mono text-[#646873]">
                      {paper.status || "READY"}
                    </span>
                  </div>
                  <h3 className="text-sm font-bold text-[#171717] line-clamp-2 mb-1">{paper.title}</h3>
                  <p className="text-xs text-[#646873] truncate mb-4">
                    {paper.authors?.join(", ") || "Unknown Authors"}
                  </p>
                </div>

                <div className="flex items-center gap-2 pt-3 border-t border-[#E5E7EB]">
                  <button
                    type="button"
                    onClick={() => {
                      selectPaper(paper.id);
                      router.push("/summary");
                    }}
                    className="flex-1 py-1.5 rounded-full bg-[#171717] hover:bg-[#F05A28] text-white text-xs font-semibold transition-colors cursor-pointer"
                  >
                    Open 4–5 Section Doc
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      selectPaper(paper.id);
                      router.push("/intuition");
                    }}
                    className="px-3.5 py-1.5 rounded-full bg-white border border-[#E5E7EB] text-xs font-medium text-[#646873] hover:text-[#171717] cursor-pointer"
                  >
                    Math
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <UploadPaperModal isOpen={uploadOpen} onClose={() => setUploadOpen(false)} />
    </div>
  );
}
