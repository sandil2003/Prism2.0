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
      <div className="relative overflow-hidden bg-white border border-[#E8E6DF] rounded-[32px] p-10 md:p-14 shadow-xs flex flex-col items-center">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-20 w-72 h-72 rounded-full blur-3xl opacity-35"
          style={{
            background:
              "radial-gradient(circle, rgba(224,59,104,0.28) 0%, rgba(246,190,50,0.22) 45%, rgba(56,182,216,0.22) 75%, transparent 100%)",
          }}
        />

        <div className="relative z-10 w-16 h-16 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] flex items-center justify-center text-[#BF1E4B] mb-6">
          <span className="material-symbols-outlined text-[32px]">library_books</span>
        </div>

        <h2 className="relative z-10 font-editorial text-3xl font-semibold text-[#161B26] mb-3">
          No Paper Selected for {pageName}
        </h2>
        <p className="relative z-10 text-[15px] text-[#4A5468] max-w-md mx-auto leading-relaxed mb-8">
          {description}
        </p>

        <div className="relative z-10 flex flex-wrap items-center justify-center gap-3.5">
          <Link
            href="/bank"
            className="btn-prism min-h-[46px] text-[14px] px-7 py-2.5 inline-flex items-center gap-2"
          >
            <span>Open Paper Bank</span>
            <span className="material-symbols-outlined text-[18px]">arrow_outward</span>
          </Link>
          <Link
            href="/dashboard"
            className="btn-prism-ghost min-h-[46px] px-6 py-2.5 text-[14px] inline-flex items-center"
          >
            Overview
          </Link>
        </div>
      </div>
    </div>
  );
}
