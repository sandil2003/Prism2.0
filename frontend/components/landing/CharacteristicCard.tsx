"use client";

import React from "react";
import Link from "next/link";
import { ResearchCharacteristic } from "./types";

interface CharacteristicCardProps {
  readonly characteristic: ResearchCharacteristic;
  readonly totalStages: number;
  readonly isReducedMotion?: boolean;
}

export default function CharacteristicCard({
  characteristic,
  totalStages,
}: CharacteristicCardProps) {
  const stageFormatted = String(characteristic.stageIndex + 1).padStart(2, "0");
  const totalFormatted = String(totalStages).padStart(2, "0");

  return (
    <div className="relative w-full max-w-lg transition-all duration-300 ease-out">
      <div className="bg-white border border-[#E5E7EB] rounded-2xl p-7 md:p-8 shadow-2xs">
        <div className="flex items-center justify-between gap-4 mb-4">
          <span className="font-mono text-[11px] font-semibold tracking-wider uppercase text-[#9CA3AF]">
            {stageFormatted} / {totalFormatted} · {characteristic.badge}
          </span>
        </div>

        <h3 className="font-display text-2xl md:text-3xl font-bold text-[#171717] tracking-tight leading-snug mb-1">
          {characteristic.title}
        </h3>
        <p className="text-[12px] font-mono text-[#9CA3AF] uppercase tracking-wider mb-4">
          {characteristic.subtitle}
        </p>

        <p className="text-[15px] text-[#646873] leading-relaxed mb-6">
          {characteristic.description}
        </p>

        <div className="space-y-2.5 mb-6 border-t border-[#E5E7EB] pt-5">
          {characteristic.keyFeatures.map((feat, idx) => (
            <div key={idx} className="flex items-start gap-2.5 text-[13px] text-[#171717]">
              <span className="material-symbols-outlined text-[18px] shrink-0 text-[#F05A28]">
                check_circle
              </span>
              <span className="leading-snug">{feat}</span>
            </div>
          ))}
        </div>

        <div className="flex items-center justify-between pt-3 border-t border-[#E5E7EB]">
          <Link
            href={characteristic.targetRoute}
            className="group inline-flex items-center gap-1.5 text-[13px] font-semibold text-[#F05A28] hover:text-[#D94B1C] transition-colors"
          >
            <span>{characteristic.routeLabel}</span>
            <span className="material-symbols-outlined text-[16px] group-hover:translate-x-0.5 transition-transform">
              arrow_forward
            </span>
          </Link>

          <span className="text-[11px] font-mono text-[#9CA3AF]">
            Scroll to continue
          </span>
        </div>
      </div>
    </div>
  );
}
