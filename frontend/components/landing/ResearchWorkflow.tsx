"use client";

import React, { useState } from "react";
import { WORKFLOW_STEPS } from "./constants";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";

export default function ResearchWorkflow() {
  const [activeStep, setActiveStep] = useState<number>(3);
  const currentStep =
    WORKFLOW_STEPS.find((s) => s.stepNumber === activeStep) || WORKFLOW_STEPS[0];
  const currentFacet = prismSpectrum.getFacetByIndex(currentStep.stepNumber - 1);

  return (
    <section
      id="workflow"
      className="py-24 md:py-32 px-6 sm:px-10 lg:px-16 bg-[#FAF9F6] border-t border-[#E8E6DF]"
    >
      <div className="max-w-7xl mx-auto">
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-8 mb-16">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2.5 mb-4">
              <span className="w-8 h-[3px] rounded-full prism-hairline" />
              <span className="text-[14px] font-semibold text-[#4A5468]">
                Refracted Flow
              </span>
            </div>
            <h2 className="font-editorial text-4xl sm:text-5xl font-semibold text-[#161B26] tracking-[-0.025em] leading-[1.12] mb-4">
              One beam of raw PDF,{" "}
              <span className="italic font-normal prism-text-gradient">five clear wavelengths.</span>
            </h2>
          </div>

          <p className="text-lg text-[#4A5468] max-w-md leading-[1.65]">
            Follow a single paper as it passes through the prism—from initial upload to personal notes and citations.
          </p>
        </div>

        {/* Continuous Spectrum Beam Ribbon + Interactive Nodes */}
        <div className="relative mb-12">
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
                        <span className="material-symbols-outlined text-[22px]">
                          {step.icon}
                        </span>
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

        {/* Interactive Focus Spotlight */}
        <div
          className="rounded-3xl p-7 md:p-9 transition-all duration-500 flex flex-col md:flex-row md:items-center justify-between gap-6"
          style={{
            backgroundColor: currentFacet.softWash,
            border: `1px solid ${currentFacet.borderTint}`,
          }}
        >
          <div className="flex items-start sm:items-center gap-5">
            <div
              className="w-14 h-14 rounded-2xl flex items-center justify-center shrink-0 text-white shadow-md"
              style={{ background: currentFacet.gradient }}
            >
              <span className="material-symbols-outlined text-[26px]">
                {currentStep.icon}
              </span>
            </div>
            <div>
              <p
                className="text-[13px] font-semibold mb-1"
                style={{ color: currentFacet.textOnSoft }}
              >
                {currentFacet.label} · {currentStep.role}
              </p>
              <h4 className="font-editorial text-2xl font-semibold text-[#161B26]">
                {currentStep.title}: {currentStep.inputArtifact} → {currentStep.outputArtifact}
              </h4>
            </div>
          </div>

          <p className="text-[15px] text-[#4A5468] max-w-md leading-relaxed">
            {currentStep.description}
          </p>
        </div>
      </div>
    </section>
  );
}
