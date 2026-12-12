"use client";

import React from "react";
import Link from "next/link";
import { PLATFORM_CAPABILITIES } from "./constants";
import PrismIcon from "@/components/ui/PrismIcon";
import MathFormula from "@/components/ui/MathFormula";

export default function PlatformCapabilities() {
  const readerCap = PLATFORM_CAPABILITIES.find((c) => c.id === "summary") || PLATFORM_CAPABILITIES[0];
  const bankCap = PLATFORM_CAPABILITIES.find((c) => c.id === "library") || PLATFORM_CAPABILITIES[1];
  const mathCap = PLATFORM_CAPABILITIES.find((c) => c.id === "intuition") || PLATFORM_CAPABILITIES[2];
  const citationCap = PLATFORM_CAPABILITIES.find((c) => c.id === "citation-map") || PLATFORM_CAPABILITIES[3];
  const projectsCap = PLATFORM_CAPABILITIES.find((c) => c.id === "projects") || PLATFORM_CAPABILITIES[4];

  return (
    <section
      id="capabilities"
      className="py-14 md:py-32 px-4 sm:px-10 lg:px-16 bg-[#FFFFFF] border-t border-[#E8E6DF]"
    >
      <div className="max-w-7xl mx-auto">
        {/* Editorial Section Header */}
        <div className="max-w-3xl mb-10 sm:mb-14 md:mb-16">
          <h2 className="font-editorial text-3xl sm:text-5xl lg:text-[52px] font-semibold text-[#161B26] tracking-[-0.025em] leading-[1.12] mb-4 sm:mb-5">
            Five luminous rooms for{" "}
            <span className="italic font-normal text-[#BF1E4B]">understanding</span> a paper.
          </h2>
          <p className="text-base sm:text-lg text-[#4A5468] leading-[1.68]">
            Each part of Prism carries a color from the prism itself—guiding you smoothly from your personal library to deep mathematical intuition and living citations.
          </p>
        </div>

        {/* Asymmetric Prism Atelier Bento */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 md:gap-7">
          {/* Tile 1 (7 cols): Gold Facet — 4–5 Section Comprehension */}
          <div className="lg:col-span-7 relative overflow-hidden rounded-[24px] sm:rounded-[30px] p-5 sm:p-8 md:p-10 bg-gradient-to-br from-[#FEF9E7] via-[#FFFDF7] to-[#FFFFFF] border border-[#F6DF98] flex flex-col justify-between gap-6 sm:gap-8">
            <div
              aria-hidden="true"
              className="absolute -right-16 -top-16 w-64 h-64 rounded-full blur-3xl opacity-45 pointer-events-none"
              style={{ background: "radial-gradient(circle, #F6BE32 0%, transparent 70%)" }}
            />

            <div className="relative z-10">
              <div className="flex flex-wrap items-center justify-between gap-2 sm:gap-3 mb-5">
                <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/90 border border-[#F6DF98] text-[13px] font-semibold text-[#925305]">
                  <PrismIcon name={readerCap.icon} size={18} className="text-[#D89617]" />
                  <span>{readerCap.badge}</span>
                </span>
                <span className="text-[13px] font-medium text-[#925305]">
                  {readerCap.previewMetric}
                </span>
              </div>

              <h3 className="font-editorial text-2xl sm:text-3xl font-semibold text-[#161B26] mb-3">
                {readerCap.title}
              </h3>
              <p className="text-[16px] text-[#4A5468] leading-[1.68] max-w-xl mb-6">
                {readerCap.description}
              </p>

              {/* Soft editorial manuscript preview */}
              <div className="rounded-2xl bg-white/90 border border-[#F6DF98]/80 p-5 space-y-3 shadow-xs">
                <div className="flex flex-wrap gap-2">
                  {[
                    { label: "1. Motivation", bg: "#FDF1F5", color: "#931338" },
                    { label: "2. Architecture", bg: "#FEF9E7", color: "#925305" },
                    { label: "3. Math Intuition", bg: "#EDFBF3", color: "#0A5C36" },
                    { label: "4. Results", bg: "#ECF8FC", color: "#14667D" },
                  ].map((pill) => (
                    <span
                      key={pill.label}
                      className="px-3 py-1 rounded-full text-[13px] font-semibold"
                      style={{ backgroundColor: pill.bg, color: pill.color }}
                    >
                      {pill.label}
                    </span>
                  ))}
                </div>
                <p className="text-[14px] text-[#4A5468] leading-relaxed">
                  &ldquo;Self-attention connects every token pair directly in constant path length, removing the sequential bottleneck of recurrent encoders.&rdquo;
                </p>
              </div>
            </div>

            <div className="relative z-10 flex items-center justify-between pt-2">
              <Link
                href={readerCap.route}
                className="inline-flex items-center gap-2 min-h-[42px] px-5 py-2 rounded-full bg-[#D89617] hover:bg-[#B26707] text-white text-[14px] font-semibold transition-colors"
              >
                <span>Open Summary</span>
                <PrismIcon name="arrow_outward" size={17} />
              </Link>
            </div>
          </div>

          {/* Tile 2 (5 cols): Ruby Facet — Manual Paper Bank */}
          <div className="lg:col-span-5 relative overflow-hidden rounded-[24px] sm:rounded-[30px] p-5 sm:p-8 md:p-10 bg-gradient-to-br from-[#FDF1F5] via-[#FFF9FB] to-[#FFFFFF] border border-[#F3C4D3] flex flex-col justify-between gap-6 sm:gap-8">
            <div
              aria-hidden="true"
              className="absolute -right-12 -bottom-12 w-56 h-56 rounded-full blur-3xl opacity-40 pointer-events-none"
              style={{ background: "radial-gradient(circle, #E03B68 0%, transparent 70%)" }}
            />

            <div className="relative z-10">
              <div className="flex flex-wrap items-center justify-between gap-2 sm:gap-3 mb-5">
                <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/90 border border-[#F3C4D3] text-[13px] font-semibold text-[#931338]">
                  <PrismIcon name={bankCap.icon} size={18} className="text-[#BF1E4B]" />
                  <span>{bankCap.badge}</span>
                </span>
                <span className="text-[13px] font-medium text-[#931338]">
                  {bankCap.previewMetric}
                </span>
              </div>

              <h3 className="font-editorial text-2xl sm:text-3xl font-semibold text-[#161B26] mb-3">
                {bankCap.title}
              </h3>
              <p className="text-[16px] text-[#4A5468] leading-[1.68] mb-6">
                {bankCap.description}
              </p>

              <div className="space-y-2.5">
                {[
                  { title: "Attention Is All You Need", meta: "Transformers · 2017" },
                  { title: "Denoising Diffusion Models", meta: "Generative · 2020" },
                ].map((item) => (
                  <div
                    key={item.title}
                    className="bg-white/90 border border-[#F3C4D3]/80 rounded-2xl px-4 py-3 flex items-center justify-between gap-3"
                  >
                    <div className="min-w-0">
                      <p className="text-[14px] font-semibold text-[#161B26] truncate">
                        {item.title}
                      </p>
                      <p className="text-[13px] text-[#6E788C]">{item.meta}</p>
                    </div>
                    <span className="w-2.5 h-2.5 rounded-full bg-[#BF1E4B] shrink-0" />
                  </div>
                ))}
              </div>
            </div>

            <div className="relative z-10 pt-2">
              <Link
                href={bankCap.route}
                className="inline-flex items-center gap-2 min-h-[42px] px-5 py-2 rounded-full bg-[#BF1E4B] hover:bg-[#931338] text-white text-[14px] font-semibold transition-colors"
              >
                <span>Open Paper Bank</span>
                <PrismIcon name="arrow_outward" size={17} />
              </Link>
            </div>
          </div>

          {/* Tile 3 (5 cols): Emerald Facet — Mathematical Intuition */}
          <div className="lg:col-span-5 relative overflow-hidden rounded-[24px] sm:rounded-[30px] p-5 sm:p-8 md:p-10 bg-gradient-to-br from-[#EDFBF3] via-[#F7FEFA] to-[#FFFFFF] border border-[#B6EBD0] flex flex-col justify-between gap-6 sm:gap-8">
            <div
              aria-hidden="true"
              className="absolute -left-12 -bottom-12 w-56 h-56 rounded-full blur-3xl opacity-40 pointer-events-none"
              style={{ background: "radial-gradient(circle, #3DD68C 0%, transparent 70%)" }}
            />

            <div className="relative z-10">
              <div className="flex flex-wrap items-center justify-between gap-2 sm:gap-3 mb-5">
                <span className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/90 border border-[#B6EBD0] text-[13px] font-semibold text-[#0A5C36]">
                  <PrismIcon name={mathCap.icon} size={18} className="text-[#1EB36E]" />
                  <span>{mathCap.badge}</span>
                </span>
                <span className="text-[13px] font-medium text-[#0A5C36]">
                  {mathCap.previewMetric}
                </span>
              </div>

              <h3 className="font-editorial text-2xl sm:text-3xl font-semibold text-[#161B26] mb-3">
                {mathCap.title}
              </h3>
              <p className="text-[16px] text-[#4A5468] leading-[1.68] mb-6">
                {mathCap.description}
              </p>

              <div className="bg-white/90 border border-[#B6EBD0] rounded-2xl px-3 sm:px-4 lg:px-3 xl:px-4 py-5 text-center overflow-x-auto">
                <div className="text-[#161B26] text-[10.5px] sm:text-[14px] lg:text-[10.5px] xl:text-[15px] mb-2.5 [&_.katex-display]:my-0 [&_.katex]:text-[1.02em] xl:[&_.katex]:text-[1.05em]">
                  <MathFormula
                    math="\operatorname{Attention}(Q, K, V) = \operatorname{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}}\right)V"
                    block={true}
                  />
                </div>
                <p className="text-[13px] text-[#0F7E4A]">
                  Dividing by{" "}
                  <MathFormula
                    math="\sqrt{d_k}"
                    className="text-[#0A5C36] [&_.katex]:text-[1.05em]"
                  />{" "}
                  keeps gradients bright and stable.
                </p>
              </div>
            </div>

            <div className="relative z-10 pt-2">
              <Link
                href={mathCap.route}
                className="inline-flex items-center gap-2 min-h-[42px] px-5 py-2 rounded-full bg-[#0F7E4A] hover:bg-[#0A5C36] text-white text-[14px] font-semibold transition-colors"
              >
                <span>Explore Math Intuition</span>
                <PrismIcon name="arrow_outward" size={17} />
              </Link>
            </div>
          </div>

          {/* Tile 4 (7 cols): Cerulean + Spectrum — Citation Lineage & Research Projects */}
          <div className="lg:col-span-7 relative overflow-hidden rounded-[24px] sm:rounded-[30px] p-5 sm:p-8 md:p-10 bg-gradient-to-br from-[#ECF8FC] via-[#F7FCFE] to-[#FFFFFF] border border-[#B6E2EF] flex flex-col justify-between gap-6 sm:gap-8">
            <div
              aria-hidden="true"
              className="absolute -right-14 -bottom-14 w-64 h-64 rounded-full blur-3xl opacity-45 pointer-events-none"
              style={{ background: "radial-gradient(circle, #38B6D8 0%, transparent 70%)" }}
            />

            <div className="relative z-10 grid grid-cols-1 md:grid-cols-2 gap-7 items-start">
              <div>
                <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/90 border border-[#B6E2EF] text-[13px] font-semibold text-[#14667D] mb-4">
                  <PrismIcon name={citationCap.icon} size={18} className="text-[#248FAD]" />
                  <span>{citationCap.badge}</span>
                </div>
                <h3 className="font-editorial text-2xl font-semibold text-[#161B26] mb-2.5">
                  {citationCap.title}
                </h3>
                <p className="text-[15px] text-[#4A5468] leading-[1.65] mb-5">
                  {citationCap.description}
                </p>

                {/* Artistic mini constellation */}
                <div className="bg-white/90 border border-[#B6E2EF] rounded-2xl p-4">
                  <svg viewBox="0 0 280 96" className="w-full h-24">
                    <line x1="56" y1="48" x2="140" y2="48" stroke="#E03B68" strokeWidth="2" strokeOpacity="0.6" />
                    <line x1="140" y1="48" x2="224" y2="26" stroke="#1EB36E" strokeWidth="2" strokeOpacity="0.6" />
                    <line x1="140" y1="48" x2="224" y2="70" stroke="#38B6D8" strokeWidth="2" strokeOpacity="0.6" />
                    <circle cx="56" cy="48" r="16" fill="#FDF1F5" stroke="#E03B68" strokeWidth="2" />
                    <text x="56" y="52" textAnchor="middle" fontSize="12" fill="#931338" fontWeight="600">
                      14
                    </text>
                    <circle cx="140" cy="48" r="22" fill="#161B26" />
                    <text x="140" y="52" textAnchor="middle" fontSize="12" fill="#FFFFFF" fontWeight="600">
                      Core
                    </text>
                    <circle cx="224" cy="26" r="15" fill="#EDFBF3" stroke="#1EB36E" strokeWidth="2" />
                    <text x="224" y="30" textAnchor="middle" fontSize="12" fill="#0F7E4A" fontWeight="600">
                      18
                    </text>
                    <circle cx="224" cy="70" r="15" fill="#ECF8FC" stroke="#248FAD" strokeWidth="2" />
                    <text x="224" y="74" textAnchor="middle" fontSize="12" fill="#14667D" fontWeight="600">
                      20
                    </text>
                  </svg>
                </div>
              </div>

              <div className="md:border-l md:border-[#B6E2EF]/70 md:pl-7">
                <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-white/90 border border-[#E8E6DF] text-[13px] font-semibold text-[#161B26] mb-4">
                  <PrismIcon name={projectsCap.icon} size={18} className="text-[#161B26]" />
                  <span>{projectsCap.badge}</span>
                </div>
                <h3 className="font-editorial text-2xl font-semibold text-[#161B26] mb-2.5">
                  {projectsCap.title}
                </h3>
                <p className="text-[15px] text-[#4A5468] leading-[1.65] mb-5">
                  {projectsCap.description}
                </p>

                <div className="flex flex-wrap gap-2">
                  <span className="px-3.5 py-1.5 rounded-full bg-[#FDF1F5] text-[#931338] text-[13px] font-semibold">
                    #baselines
                  </span>
                  <span className="px-3.5 py-1.5 rounded-full bg-[#FEF9E7] text-[#925305] text-[13px] font-semibold">
                    Key Ref
                  </span>
                  <span className="px-3.5 py-1.5 rounded-full bg-[#EDFBF3] text-[#0A5C36] text-[13px] font-semibold">
                    BibTeX &amp; RIS
                  </span>
                </div>
              </div>
            </div>

            <div className="relative z-10 flex flex-wrap items-center gap-3 pt-2">
              <Link
                href={citationCap.route}
                className="inline-flex items-center gap-2 min-h-[42px] px-5 py-2 rounded-full bg-[#248FAD] hover:bg-[#14667D] text-white text-[14px] font-semibold transition-colors"
              >
                <span>Open Citation Map</span>
                <PrismIcon name="arrow_outward" size={17} />
              </Link>
              <Link
                href={projectsCap.route}
                className="btn-prism-ghost inline-flex items-center gap-2 min-h-[42px] px-5 py-2 text-[14px]"
              >
                <span>Open Projects</span>
                <PrismIcon name="arrow_forward" size={17} />
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
