"use client";

import React, { useRef } from "react";
import InteractiveResearchLogo from "./InteractiveResearchLogo";
import CharacteristicCard from "./CharacteristicCard";
import { useScrollProgress } from "./useScrollProgress";

export default function InteractiveLogoStory() {
  const containerRef = useRef<HTMLDivElement>(null);
  const { state, characteristics, activeCharacteristic, jumpToStage } =
    useScrollProgress(containerRef);

  return (
    <section
      id="story"
      ref={containerRef}
      className="relative w-full h-[340vh] bg-[#F7F8FA] border-y border-[#E5E7EB] text-[#171717] select-none"
    >
      {/* Sticky Stage below 64px Navbar */}
      <div className="sticky top-16 h-[calc(100vh-4rem)] w-full flex flex-col justify-between items-center py-6 px-4 md:px-12 overflow-hidden">
        {/* Stage Header & Section Scrubber */}
        <div className="w-full max-w-6xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-3 pt-1 z-20">
          <span className="font-sans text-xs font-semibold tracking-wider text-[#646873] uppercase">
            How Prism Works
          </span>

          {/* Quick Stage Jump Pills */}
          <div className="flex items-center gap-1 p-1 bg-white rounded-full border border-[#E5E7EB]">
            {characteristics.map((c, idx) => {
              const isActive = idx === state.activeStageIndex;
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => jumpToStage(idx)}
                  className={`px-3 py-1 rounded-full text-[11px] font-mono font-semibold transition-all duration-200 cursor-pointer ${
                    isActive
                      ? "bg-[#F05A28] text-white"
                      : "text-[#646873] hover:text-[#171717]"
                  }`}
                  title={c.title}
                >
                  0{idx + 1}
                </button>
              );
            })}
          </div>
        </div>

        {/* Central Stage: Sticky Logo as Visual Anchor + Characteristic Card */}
        <div className="w-full max-w-6xl mx-auto flex-1 flex flex-col lg:flex-row items-center justify-center gap-8 lg:gap-16 relative z-10 my-auto">
          <div className="relative flex items-center justify-center shrink-0 w-[200px] sm:w-[270px] md:w-[330px] lg:w-[400px]">
            <InteractiveResearchLogo
              transforms={state.transforms}
              activeAnchorPoint={activeCharacteristic.anchorPoint}
              activeAccentHex={activeCharacteristic.accentHex}
              className="w-full aspect-[600/560]"
            />
          </div>

          <div className="w-full lg:w-1/2 flex items-center justify-center lg:justify-start">
            <CharacteristicCard
              characteristic={activeCharacteristic}
              totalStages={characteristics.length}
              isReducedMotion={state.isReducedMotion}
            />
          </div>
        </div>

        {/* Bottom Progress Track */}
        <div className="w-full max-w-6xl mx-auto flex items-center justify-between gap-6 pb-1 z-20">
          <span className="font-mono text-[11px] text-[#9CA3AF] hidden sm:inline-block">
            STAGE {state.activeStageIndex + 1} OF {characteristics.length} · {activeCharacteristic.badge}
          </span>

          <div className="flex-1 max-w-md mx-auto sm:mx-0 h-1.5 bg-[#E5E7EB] rounded-full overflow-hidden">
            <div
              className="h-full bg-[#F05A28] rounded-full transition-all duration-100 ease-out"
              style={{ width: `${Math.round(state.progress * 100)}%` }}
            />
          </div>

          <div className="flex items-center gap-1.5 text-[11px] font-mono text-[#9CA3AF]">
            <span>{Math.round(state.progress * 100)}%</span>
            <span className="material-symbols-outlined text-[14px]">expand_more</span>
          </div>
        </div>
      </div>
    </section>
  );
}
