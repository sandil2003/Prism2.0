"use client";

import React, { useState } from "react";
import { WORKFLOW_STEPS } from "./constants";

export default function ResearchWorkflow() {
  const [activeStep, setActiveStep] = useState<number>(1);

  return (
    <section id="workflow" className="py-24 px-6 md:px-12 bg-[#F7F8FA] border-t border-[#E5E7EB]">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="text-center max-w-2xl mx-auto mb-14">
          <p className="font-mono text-xs font-semibold tracking-wider uppercase text-[#F05A28] mb-2">
            Pipeline Architecture
          </p>
          <h2 className="font-display text-3xl sm:text-4xl font-bold text-[#171717] tracking-tight mb-3">
            From raw PDF to structured intuition
          </h2>
          <p className="text-base text-[#646873] leading-relaxed">
            A five-stage pipeline powered by Docling and background-calibrated multimodal synthesis.
          </p>
        </div>

        {/* 5-Step Pipeline Grid */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          {WORKFLOW_STEPS.map((step) => {
            const isSelected = step.stepNumber === activeStep;
            return (
              <button
                key={step.stepNumber}
                type="button"
                onClick={() => setActiveStep(step.stepNumber)}
                className={`text-left p-5 rounded-2xl border transition-all duration-200 flex flex-col justify-between cursor-pointer ${
                  isSelected
                    ? "bg-white border-[#F05A28] shadow-xs"
                    : "bg-white border-[#E5E7EB] hover:border-[#9CA3AF]"
                }`}
              >
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <span
                      className={`font-mono text-[11px] font-bold px-2 py-0.5 rounded-full ${
                        isSelected
                          ? "bg-[#FFF1EB] text-[#F05A28]"
                          : "bg-[#F7F8FA] text-[#646873]"
                      }`}
                    >
                      0{step.stepNumber}
                    </span>
                    <span
                      className={`material-symbols-outlined text-[20px] ${
                        isSelected ? "text-[#F05A28]" : "text-[#9CA3AF]"
                      }`}
                    >
                      {step.icon}
                    </span>
                  </div>

                  <h4 className="font-display text-base font-bold text-[#171717] mb-1">
                    {step.title}
                  </h4>
                  <p className="text-[11px] font-mono text-[#9CA3AF] uppercase tracking-wider mb-3">
                    {step.role}
                  </p>
                  <p className="text-[13px] text-[#646873] leading-relaxed">
                    {step.description}
                  </p>
                </div>
              </button>
            );
          })}
        </div>
      </div>
    </section>
  );
}
