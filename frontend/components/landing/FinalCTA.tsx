"use client";

import React from "react";
import Link from "next/link";

export default function FinalCTA() {
  return (
    <section className="py-20 px-6 md:px-12 bg-white border-t border-[#E5E7EB]">
      <div className="max-w-4xl mx-auto bg-[#FFF1EB]/60 border border-[#F05A28]/20 rounded-3xl p-10 md:p-14 text-center">
        <p className="font-mono text-xs font-semibold tracking-wider uppercase text-[#F05A28] mb-3">
          Start Reading Smarter
        </p>

        <h2 className="font-display text-3xl sm:text-4xl font-bold text-[#171717] tracking-tight leading-tight mb-4">
          Turn dense research papers into connected understanding.
        </h2>

        <p className="text-base text-[#646873] max-w-xl mx-auto leading-relaxed mb-8">
          Calibrate your reading profile, organize your manual Paper Bank, and distill every paper into a clear 4–5 section guide.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-3.5">
          <Link
            href="/signup"
            className="btn-primary text-sm px-7 py-3 inline-flex items-center gap-2"
          >
            <span>Get Started</span>
            <span className="material-symbols-outlined text-[16px]">arrow_outward</span>
          </Link>

          <Link
            href="/login"
            className="inline-flex items-center justify-center bg-white hover:bg-[#F7F8FA] text-[#171717] border border-[#E5E7EB] text-sm font-semibold px-6 py-3 rounded-full transition-colors"
          >
            Sign In
          </Link>
        </div>
      </div>
    </section>
  );
}
