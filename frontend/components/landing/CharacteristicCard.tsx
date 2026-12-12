"use client";

import React from "react";
import Link from "next/link";
import { ResearchCharacteristic } from "./types";
import { prismSpectrum } from "@/lib/theme/prismSpectrum";
import PrismIcon from "@/components/ui/PrismIcon";

interface CharacteristicCardProps {
  readonly characteristic: ResearchCharacteristic;
  readonly totalStages: number;
  readonly isReducedMotion?: boolean;
}

export default function CharacteristicCard({
  characteristic,
}: CharacteristicCardProps) {
  const facetPalette = prismSpectrum.getFacetByIndex(characteristic.stageIndex);

  return (
    <div className="relative w-full max-w-xl transition-all duration-500 ease-out">
      {/* Open, borderless editorial typography — no boxed card chrome */}
      <div className="py-2 lg:py-6">
        <div
          className="inline-flex items-center gap-2.5 px-4 py-1.5 rounded-full text-[13px] font-semibold mb-3 lg:mb-5 border"
          style={{
            backgroundColor: facetPalette.softWash,
            borderColor: facetPalette.borderTint,
            color: facetPalette.textOnSoft,
          }}
        >
          <span
            className="w-2 h-2 rounded-full"
            style={{ backgroundColor: facetPalette.bright }}
          />
          <span>{characteristic.badge}</span>
        </div>

        <h3 className="font-editorial text-2xl sm:text-4xl lg:text-[46px] font-semibold text-[#161B26] tracking-[-0.025em] leading-[1.12] mb-1.5 lg:mb-2">
          {characteristic.title}
        </h3>

        <p
          className="font-editorial italic text-base sm:text-lg md:text-xl mb-3 lg:mb-5"
          style={{ color: facetPalette.base }}
        >
          {characteristic.subtitle}
        </p>

        <p className="text-sm sm:text-base md:text-[17px] text-[#4A5468] leading-[1.65] lg:leading-[1.72] mb-5 lg:mb-8">
          {characteristic.description}
        </p>

        <div className="space-y-2.5 lg:space-y-3.5 mb-5 lg:mb-9">
          {characteristic.keyFeatures.map((feat, idx) => (
            <div key={idx} className="flex items-start gap-3.5 text-[14px] sm:text-[15px] text-[#161B26]">
              <span
                aria-hidden="true"
                className="w-2.5 h-2.5 rotate-45 mt-2 shrink-0 rounded-[2px]"
                style={{
                  background: facetPalette.gradient,
                  boxShadow: `0 0 10px ${facetPalette.bright}66`,
                }}
              />
              <span className="leading-relaxed">{feat}</span>
            </div>
          ))}
        </div>

        <div className="flex items-center">
          <Link
            href={characteristic.targetRoute}
            className="group inline-flex items-center gap-2.5 min-h-[46px] px-6 py-2.5 rounded-full text-[14px] font-semibold transition-all duration-200 hover:-translate-y-0.5"
            style={{
              backgroundColor: facetPalette.softWash,
              color: facetPalette.textOnSoft,
              border: `1px solid ${facetPalette.borderTint}`,
            }}
          >
            <span>{characteristic.routeLabel}</span>
            <PrismIcon name="arrow_forward" size={18} className="group-hover:translate-x-1 transition-transform" />
          </Link>
        </div>
      </div>
    </div>
  );
}
