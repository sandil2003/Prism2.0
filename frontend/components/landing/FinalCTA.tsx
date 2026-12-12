"use client";

import React from "react";
import Link from "next/link";
import PrismIcon from "@/components/ui/PrismIcon";

export default function FinalCTA() {
  return (
    <section className="py-14 md:py-28 px-4 sm:px-10 lg:px-16 bg-[#FAF9F6]">
      <div className="max-w-7xl mx-auto relative overflow-hidden rounded-[28px] sm:rounded-[36px] bg-[#161B26] text-white py-14 sm:py-20 md:py-28 px-5 sm:px-8 md:px-16 text-center shadow-2xl">
        {/* Soft Internal Prism Caustics */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-24 -left-16 w-96 h-96 rounded-full blur-3xl opacity-35"
          style={{ background: "radial-gradient(circle, #E03B68 0%, transparent 70%)" }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-20 right-12 w-80 h-80 rounded-full blur-3xl opacity-30"
          style={{ background: "radial-gradient(circle, #F6BE32 0%, transparent 70%)" }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-24 left-1/3 w-96 h-96 rounded-full blur-3xl opacity-30"
          style={{ background: "radial-gradient(circle, #3DD68C 0%, transparent 70%)" }}
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -bottom-20 -right-12 w-96 h-96 rounded-full blur-3xl opacity-35"
          style={{ background: "radial-gradient(circle, #38B6D8 0%, transparent 70%)" }}
        />

        <div className="relative z-10 max-w-3xl mx-auto">
          <div className="inline-flex items-center gap-2.5 px-4 py-1.5 rounded-full bg-white/10 border border-white/15 text-[13px] font-semibold text-white/90 mb-6 sm:mb-7">
            <span className="w-2 h-2 rounded-full bg-[#3DD68C]" />
            <span>Your Research Workspace Awaits</span>
          </div>

          <h2 className="font-editorial text-3xl sm:text-5xl lg:text-[54px] font-semibold text-white tracking-[-0.025em] leading-[1.12] mb-5 sm:mb-6">
            Turn dense literature into{" "}
            <span className="italic font-normal text-[#F6BE32]">connected understanding.</span>
          </h2>

          <p className="text-base sm:text-lg text-white/75 max-w-xl mx-auto leading-[1.7] mb-8 sm:mb-10">
            Calibrate your reading profile, curate your manual Paper Bank, and unfold every paper into clear comprehension, math intuition, and citations.
          </p>

          <div className="flex flex-col sm:flex-row flex-wrap items-stretch sm:items-center justify-center gap-3 sm:gap-4">
            <Link
              href="/signup"
              className="w-full sm:w-auto min-h-[50px] sm:min-h-[52px] px-8 py-3.5 rounded-full bg-white text-[#161B26] hover:bg-[#FAF9F6] text-[15px] font-semibold inline-flex items-center justify-center gap-2.5 shadow-xl transition-transform hover:-translate-y-0.5"
            >
              <span>Create Free Account</span>
              <PrismIcon name="arrow_outward" size={18} />
            </Link>

            <Link
              href="/login"
              className="w-full sm:w-auto min-h-[50px] sm:min-h-[52px] px-7 py-3.5 rounded-full bg-white/10 hover:bg-white/18 text-white border border-white/20 text-[15px] font-semibold inline-flex items-center justify-center transition-colors"
            >
              Sign In
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
