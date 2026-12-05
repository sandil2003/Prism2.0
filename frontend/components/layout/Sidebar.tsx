"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { usePaperContext } from "@/lib/context/PaperContext";
import UploadPaperModal from "@/components/ui/UploadPaperModal";

const WORKSPACE_LINKS = [
  { label: "Overview", href: "/dashboard", icon: "grid_view" },
  { label: "Paper Bank", href: "/bank", icon: "folder_open" },
  { label: "Research Projects", href: "/projects", icon: "workspaces" },
];

const READER_LINKS = [
  { label: "4–5 Section Doc", href: "/summary", icon: "auto_awesome" },
  { label: "Math Intuition", href: "/intuition", icon: "calculate" },
  { label: "Citation Map", href: "/citation-map", icon: "account_tree" },
  { label: "Future Work", href: "/future-work", icon: "explore" },
];

export default function Sidebar() {
  const pathname = usePathname();
  const { selectedPaper, activeJob } = usePaperContext();
  const [isUploadOpen, setIsUploadOpen] = useState(false);

  const renderNavLink = (item: { label: string; href: string; icon: string; badge?: string }) => {
    const isActive = pathname === item.href || pathname.startsWith(`${item.href}/`);
    return (
      <Link
        key={item.href}
        href={item.href}
        className={`flex items-center justify-between px-3 py-2 rounded-xl text-[13px] font-medium transition-colors ${
          isActive
            ? "bg-[#FFF1EB] text-[#F05A28] font-semibold"
            : "text-[#646873] hover:text-[#171717] hover:bg-[#F7F8FA]"
        }`}
      >
        <span className="flex items-center gap-2.5">
          <span className={`material-symbols-outlined text-[19px] ${isActive ? "text-[#F05A28]" : "text-[#646873]"}`}>
            {item.icon}
          </span>
          <span>{item.label}</span>
        </span>
        {item.badge && (
          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#FFF1EB] text-[#F05A28]">
            {item.badge}
          </span>
        )}
      </Link>
    );
  };

  return (
    <>
      <nav className="hidden md:flex flex-col h-[calc(100vh-4rem)] fixed left-0 top-16 py-5 px-4 bg-white border-r border-[#E5E7EB] w-64 z-20 font-sans">
        <div className="mb-5">
          <p className="px-3 mb-2 text-[10px] font-bold uppercase tracking-wider text-[#9CA3AF]">Workspace</p>
          <div className="flex flex-col gap-1">{WORKSPACE_LINKS.map(renderNavLink)}</div>
        </div>

        <div className="mb-5">
          <p className="px-3 mb-2 text-[10px] font-bold uppercase tracking-wider text-[#9CA3AF]">Paper Reader</p>
          <div className="flex flex-col gap-1">{READER_LINKS.map(renderNavLink)}</div>
        </div>

        <div>
          <p className="px-3 mb-2 text-[10px] font-bold uppercase tracking-wider text-[#9CA3AF]">Preferences</p>
          {renderNavLink({ label: "Profile & Templates", href: "/settings", icon: "tune" })}
        </div>

        {/* Live Active Job Pill */}
        {activeJob && activeJob.status !== "COMPLETED" && (
          <div className="mt-4 p-3 rounded-xl bg-[#FFF1EB] border border-[#F05A28]/25">
            <div className="flex items-center justify-between text-[11px] font-semibold text-[#F05A28] mb-1">
              <span>{activeJob.status}</span>
              <span className="font-mono">{Math.round(activeJob.progress)}%</span>
            </div>
            <p className="text-[11px] text-[#646873] truncate mb-1.5">{activeJob.currentStep}</p>
            <div className="w-full h-1.5 bg-white rounded-full overflow-hidden">
              <div className="h-full bg-[#F05A28] transition-all" style={{ width: `${activeJob.progress}%` }} />
            </div>
          </div>
        )}

        {/* Selected Paper Card */}
        <div className="mt-auto mb-3 p-3 bg-[#F7F8FA] rounded-xl border border-[#E5E7EB]">
          <div className="flex items-center justify-between mb-1">
            <span className="text-[10px] font-bold text-[#9CA3AF] uppercase tracking-wider">Active Paper</span>
            <span className={`w-2 h-2 rounded-full ${selectedPaper ? "bg-emerald-500" : "bg-[#F5BE2E]"}`} />
          </div>
          {selectedPaper ? (
            <div>
              <p className="text-xs font-semibold text-[#171717] line-clamp-2 leading-snug">{selectedPaper.title}</p>
              <div className="flex items-center justify-between mt-2 pt-2 border-t border-[#E5E7EB]">
                <span className="text-[11px] text-[#646873] font-mono">
                  {selectedPaper.publication_year || "Paper"}
                </span>
                <Link href="/bank" className="text-[11px] text-[#646873] hover:text-[#171717] font-medium">
                  Switch
                </Link>
              </div>
            </div>
          ) : (
            <p className="text-xs text-[#646873]">Pick a paper from your Bank or upload a PDF.</p>
          )}
        </div>

        <button
          type="button"
          onClick={() => setIsUploadOpen(true)}
          className="w-full btn-primary text-[13px] py-2.5 px-4 flex items-center justify-center gap-1.5 cursor-pointer"
        >
          <span className="material-symbols-outlined text-[18px]">upload_file</span>
          <span>Upload Paper</span>
          <span className="material-symbols-outlined text-[15px]">arrow_outward</span>
        </button>
      </nav>

      <UploadPaperModal isOpen={isUploadOpen} onClose={() => setIsUploadOpen(false)} />
    </>
  );
}
