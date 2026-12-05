"use client";

import Link from "next/link";

interface EmptyPaperStateProps {
  pageName?: string;
  description?: string;
}

export default function EmptyPaperState({
  pageName = "Analysis",
  description = "Select a research paper from your Paper Bank to begin.",
}: EmptyPaperStateProps) {
  return (
    <div className="max-w-3xl mx-auto px-6 py-20 text-center font-sans">
      <div className="bg-white border border-[#E5E7EB] rounded-2xl p-10 md:p-14 shadow-sm flex flex-col items-center">
        <div className="w-16 h-16 rounded-2xl bg-[#FFF1EB] border border-[#F05A28]/20 flex items-center justify-center text-[#F05A28] mb-6">
          <span className="material-symbols-outlined text-[32px]">library_books</span>
        </div>

        <h2 className="text-2xl font-bold text-[#171717] mb-3">
          No Paper Selected for {pageName}
        </h2>
        <p className="text-sm text-[#646873] max-w-md mx-auto leading-relaxed mb-8">{description}</p>

        <div className="flex flex-wrap items-center justify-center gap-3">
          <Link href="/bank" className="btn-primary text-sm px-6 py-2.5 flex items-center gap-2">
            <span>Open Paper Bank</span>
            <span className="material-symbols-outlined text-[17px]">arrow_outward</span>
          </Link>
          <Link
            href="/dashboard"
            className="px-5 py-2.5 rounded-full border border-[#E5E7EB] text-sm font-medium text-[#646873] hover:text-[#171717]"
          >
            Overview
          </Link>
        </div>
      </div>
    </div>
  );
}
