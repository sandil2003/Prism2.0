"use client";

import React, { useState } from "react";
import { WORKFLOW_STEPS } from "./constants";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import PrismIcon from "@/components/ui/PrismIcon";

export default function ResearchWorkflow() {
  const [activeStep, setActiveStep] = useState<number>(3);

  return (
    <section
      id="workflow"
      className="py-14 md:py-32 px-4 sm:px-10 lg:px-16 bg-[#FAF9F6] border-t border-[#E8E6DF]"
    >
      <div className="max-w-7xl mx-auto">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-5 sm:gap-8 mb-10 sm:mb-16">
          <div className="max-w-2xl">
            <h2 className="font-editorial text-3xl sm:text-5xl font-semibold text-[#161B26] tracking-[-0.025em] leading-[1.12] mb-3 sm:mb-4">
              One beam of raw PDF,{" "}
              <span className="italic font-normal prism-text-gradient">five clear wavelengths.</span>
            </h2>
          </div>

          <p className="text-base sm:text-lg text-[#4A5468] max-w-md leading-[1.65]">
            Follow a single paper as it passes through the prism—from initial upload to personal notes and citations.
          </p>
        </div>

        {/* Continuous Spectrum Beam Ribbon + Interactive Nodes */}
        <div className="relative">
          <div
            aria-hidden="true"
            className="hidden md:block absolute top-8 left-8 right-8 h-[4px] rounded-full prism-hairline opacity-70"
          />

          <div className="grid grid-cols-1 md:grid-cols-5 gap-6 relative z-10">
            {WORKFLOW_STEPS.map((step, idx) => {
              const facet = prismSpectrum.getFacetByIndex(idx);
              const isSelected = step.stepNumber === activeStep;

              return (
                <button
                  key={step.stepNumber}
                  type="button"
                  onClick={() => setActiveStep(step.stepNumber)}
                  className={`group text-left p-6 rounded-3xl transition-all duration-300 cursor-pointer flex flex-col justify-between ${
                    isSelected
                      ? "bg-white shadow-xl -translate-y-1"
                      : "bg-white/60 hover:bg-white/95"
                  }`}
                  style={{
                    border: isSelected ? `1.5px solid ${facet.borderTint}` : "1px solid #E8E6DF",
                    boxShadow: isSelected
                      ? `0 20px 44px -20px ${facet.bright}55`
                      : undefined,
                  }}
                >
                  <div>
                    <div className="flex items-center justify-between mb-6">
                      <span
                        className="w-12 h-12 rounded-2xl flex items-center justify-center transition-transform duration-300 group-hover:scale-105"
                        style={{
                          backgroundColor: isSelected ? facet.base : facet.softWash,
                          color: isSelected ? "#FFFFFF" : facet.base,
                        }}
                      >
                        <PrismIcon name={step.icon} size={22} />
                      </span>

                      <span
                        className="w-2.5 h-2.5 rounded-full transition-transform"
                        style={{
                          backgroundColor: facet.bright,
                          transform: isSelected ? "scale(1.3)" : "scale(1)",
                        }}
                      />
                    </div>

                    <h3 className="font-editorial text-2xl font-semibold text-[#161B26] mb-1.5">
                      {step.title}
                    </h3>
                    <p
                      className="text-[13px] font-semibold mb-3"
                      style={{ color: facet.textOnSoft }}
                    >
                      {step.role}
                    </p>
                    <p className="text-[14px] text-[#4A5468] leading-[1.62]">
                      {step.description}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
