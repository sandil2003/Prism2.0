"use client";

import React, { useRef } from "react";
import InteractiveResearchLogo from "./InteractiveResearchLogo";
import CharacteristicCard from "./CharacteristicCard";
import { useScrollProgress } from "./useScrollProgress";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";

export default function InteractiveLogoStory() {
  const containerRef = useRef<HTMLDivElement>(null);
  const { state, characteristics, activeCharacteristic, jumpToStage } =
    useScrollProgress(containerRef);

  const activeFacet = prismSpectrum.getFacetByIndex(state.activeStageIndex);

  return (
    <section
      id="story"
      ref={containerRef}
      className="relative w-full min-h-[260vh] lg:h-[330vh] bg-[#FAF9F6] text-[#161B26] select-none"
    >
      {/* Sticky Prism Refraction Gallery */}
      <div className="sticky top-[76px] min-h-[calc(100vh-76px)] lg:h-[calc(100vh-76px)] w-full flex flex-col justify-center items-center py-5 sm:py-6 lg:py-8 px-6 sm:px-10 lg:px-16 overflow-y-auto lg:overflow-hidden">
        {/* Soft cross-fading ambient facet wash */}
        <div
          aria-hidden="true"
          className="absolute inset-0 pointer-events-none transition-all duration-700"
          style={{
            background: `radial-gradient(65% 60% at 28% 50%, ${activeFacet.bright}1E 0%, ${activeFacet.softWash}99 42%, transparent 78%)`,
          }}
        />

        {/* Delicate top spectrum divider */}
        <div className="absolute top-0 inset-x-0 h-[1px] bg-[#E8E6DF]" />

        <div className="relative z-10 w-full max-w-7xl mx-auto flex flex-col lg:flex-row items-center justify-between gap-5 sm:gap-8 lg:gap-16">
          {/* Left: Sculptural Animated Prism Emblem */}
          <div className="relative flex flex-col items-center justify-center shrink-0 w-[160px] sm:w-[240px] md:w-[300px] lg:w-[400px]">
            <InteractiveResearchLogo
              transforms={state.transforms}
              activeAnchorPoint={activeCharacteristic.anchorPoint}
              activeAccentHex={activeCharacteristic.accentHex}
              className="w-full aspect-[600/560]"
            />

            {/* Organic Facet Light Dots (no numbers, no percentage HUD) */}
            <div
              className="flex items-center gap-3 mt-4 px-4 py-2 rounded-full glass-surface"
              role="tablist"
              aria-label="Prism refraction chapters"
            >
              {characteristics.map((c, idx) => {
                const isActive = idx === state.activeStageIndex;
                const dotFacet = prismSpectrum.getFacetByIndex(idx);
                return (
                  <button
                    key={c.id}
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    aria-label={c.title}
                    title={c.title}
                    onClick={() => jumpToStage(idx)}
                    className="group p-1.5 cursor-pointer flex items-center gap-2 transition-all"
                  >
                    <span
                      className="block rounded-full transition-all duration-300"
                      style={{
                        width: isActive ? "28px" : "10px",
                        height: "10px",
                        background: isActive ? dotFacet.gradient : dotFacet.bright,
                        opacity: isActive ? 1 : 0.45,
                        boxShadow: isActive ? `0 0 12px ${dotFacet.bright}88` : "none",
                      }}
                    />
                  </button>
                );
              })}
            </div>
          </div>

          {/* Right: Open Editorial Narrative */}
          <div className="w-full lg:w-[54%] flex items-center justify-center lg:justify-start">
            <CharacteristicCard
              characteristic={activeCharacteristic}
              totalStages={characteristics.length}
              isReducedMotion={state.isReducedMotion}
            />
          </div>
        </div>
      </div>
    </section>
  );
}
