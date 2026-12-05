"use client";

import React, { useState } from "react";
import Link from "next/link";
import { PLATFORM_CAPABILITIES } from "./constants";

export default function PlatformCapabilities() {
  const [activeTabId, setActiveTabId] = useState<string>("library");

  const activeCapability =
    PLATFORM_CAPABILITIES.find((c) => c.id === activeTabId) || PLATFORM_CAPABILITIES[0];

  return (
    <section id="capabilities" className="py-24 px-6 md:px-12 bg-white">
      <div className="max-w-6xl mx-auto">
        {/* Section Header */}
        <div className="text-center max-w-2xl mx-auto mb-12">
          <p className="font-mono text-xs font-semibold tracking-wider uppercase text-[#F05A28] mb-2">
            Platform Capabilities
          </p>
          <h2 className="font-display text-3xl sm:text-4xl font-bold text-[#171717] tracking-tight mb-3">
            Everything needed to master a paper
          </h2>
          <p className="text-base text-[#646873] leading-relaxed">
            Five focused workspaces built around clean reading, manual organization, and verifiable math.
          </p>
        </div>

        {/* Clean Feature Navigation Tabs */}
        <div className="flex flex-wrap items-center justify-center gap-1.5 mb-10 p-1.5 bg-[#F7F8FA] rounded-full border border-[#E5E7EB] max-w-3xl mx-auto">
          {PLATFORM_CAPABILITIES.map((cap) => {
            const isActive = cap.id === activeTabId;
            return (
              <button
                key={cap.id}
                type="button"
                onClick={() => setActiveTabId(cap.id)}
                className={`flex items-center gap-2 px-4 py-2 rounded-full text-[13px] font-medium transition-colors cursor-pointer ${
                  isActive
                    ? "bg-white text-[#171717] font-semibold border border-[#E5E7EB]"
                    : "text-[#646873] hover:text-[#171717]"
                }`}
              >
                <span
                  className={`material-symbols-outlined text-[17px] ${
                    isActive ? "text-[#F05A28]" : "text-[#646873]"
                  }`}
                >
                  {cap.icon}
                </span>
                <span>{cap.title.split(" ")[0]}</span>
              </button>
            );
          })}
        </div>

        {/* Active Feature Showcase Card */}
        <div className="bg-[#F7F8FA] border border-[#E5E7EB] rounded-2xl p-8 md:p-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          {/* Left Column */}
          <div className="lg:col-span-6 flex flex-col justify-center">
            <span className="font-mono text-[11px] font-semibold text-[#F05A28] uppercase tracking-wider mb-2">
              {activeCapability.badge}
            </span>
            <h3 className="font-display text-2xl sm:text-3xl font-bold text-[#171717] mb-1.5">
              {activeCapability.title}
            </h3>
            <p className="text-xs font-mono text-[#9CA3AF] mb-4">
              {activeCapability.subtitle}
            </p>
            <p className="text-[15px] text-[#646873] leading-relaxed mb-6">
              {activeCapability.description}
            </p>

            <div className="space-y-2.5 mb-8">
              {activeCapability.highlights.map((item, idx) => (
                <div key={idx} className="flex items-start gap-2.5 text-[14px] text-[#171717]">
                  <span className="material-symbols-outlined text-[#F05A28] text-[18px] shrink-0">
                    check_circle
                  </span>
                  <span>{item}</span>
                </div>
              ))}
            </div>

            <div>
              <Link
                href={activeCapability.route}
                className="btn-primary inline-flex items-center gap-2 text-xs px-6 py-2.5"
              >
                <span>Open {activeCapability.title.split(" ")[0]}</span>
                <span className="material-symbols-outlined text-[15px]">arrow_outward</span>
              </Link>
            </div>
          </div>

          {/* Right Column: Clean Minimal UI Mock */}
          <div className="lg:col-span-6">
            <div className="bg-white border border-[#E5E7EB] rounded-2xl p-6">
              <div className="flex items-center justify-between border-b border-[#E5E7EB] pb-3 mb-4">
                <span className="text-[11px] font-mono text-[#9CA3AF]">
                  prism.app{activeCapability.route}
                </span>
                <span className="text-[11px] font-mono font-semibold text-[#F05A28]">
                  {activeCapability.previewMetric}
                </span>
              </div>

              {activeCapability.id === "library" && (
                <div className="space-y-3">
                  <div className="bg-[#F7F8FA] p-3.5 rounded-xl border border-[#E5E7EB] flex items-center justify-between">
                    <div>
                      <p className="text-[13px] font-semibold text-[#171717]">
                        Attention Is All You Need
                      </p>
                      <p className="text-[11px] text-[#646873] font-mono mt-0.5">
                        Transformers / 2017 · 15p
                      </p>
                    </div>
                    <span className="text-[11px] font-mono text-[#646873]">Indexed</span>
                  </div>

                  <div className="bg-[#F7F8FA] p-3.5 rounded-xl border border-[#E5E7EB] flex items-center justify-between">
                    <div>
                      <p className="text-[13px] font-semibold text-[#171717]">
                        Denoising Diffusion Probabilistic Models
                      </p>
                      <p className="text-[11px] text-[#646873] font-mono mt-0.5">
                        Generative / 2020 · 25p
                      </p>
                    </div>
                    <span className="text-[11px] font-mono text-[#646873]">Ready</span>
                  </div>
                </div>
              )}

              {activeCapability.id === "summary" && (
                <div className="space-y-3">
                  <div className="bg-[#FFF1EB]/70 p-3.5 rounded-xl border border-[#F05A28]/20">
                    <span className="text-[10px] font-mono font-bold text-[#F05A28] uppercase tracking-wider block mb-1">
                      Section 1 · Problem &amp; Motivation
                    </span>
                    <p className="text-[13px] text-[#171717] leading-snug">
                      Proposes the Transformer architecture relying purely on self-attention, removing sequential recurrence bottlenecks.
                    </p>
                  </div>
                  <div className="grid grid-cols-2 gap-2.5">
                    <div className="bg-[#F7F8FA] p-3 rounded-xl border border-[#E5E7EB]">
                      <span className="text-[11px] text-[#646873] block">WMT14 EN–DE</span>
                      <span className="font-mono text-[#171717] font-bold text-[13px]">28.4 BLEU</span>
                    </div>
                    <div className="bg-[#F7F8FA] p-3 rounded-xl border border-[#E5E7EB]">
                      <span className="text-[11px] text-[#646873] block">Training Cost</span>
                      <span className="font-mono text-[#171717] font-bold text-[13px]">3.5 days / 8 P100s</span>
                    </div>
                  </div>
                </div>
              )}

              {activeCapability.id === "intuition" && (
                <div className="space-y-3">
                  <div className="bg-[#F7F8FA] p-4 rounded-xl border border-[#E5E7EB]">
                    <span className="text-[10px] font-mono font-bold text-[#646873] uppercase tracking-wider block mb-2">
                      Scaled Dot-Product Attention
                    </span>
                    <div className="font-mono text-center py-2.5 text-[13px] text-[#171717] bg-white rounded-lg border border-[#E5E7EB] mb-2">
                      Attention(Q, K, V) = softmax(QKᵀ / √d_k) V
                    </div>
                    <p className="text-[12px] text-[#646873] leading-relaxed">
                      Scaling by 1 / √d_k keeps dot products balanced so gradients do not vanish inside softmax.
                    </p>
                  </div>
                </div>
              )}

              {activeCapability.id === "citation-map" && (
                <div className="bg-[#F7F8FA] p-4 rounded-xl border border-[#E5E7EB]">
                  <span className="text-[10px] font-mono font-bold text-[#646873] uppercase tracking-wider block mb-3">
                    Citation Lineage
                  </span>
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono">
                    <span className="bg-white px-2.5 py-1.5 rounded-lg border border-[#E5E7EB] text-[#171717]">
                      Bahdanau (2014)
                    </span>
                    <span className="text-[#9CA3AF]">→</span>
                    <span className="bg-[#F05A28] text-white px-2.5 py-1.5 rounded-lg font-semibold">
                      Transformer (2017)
                    </span>
                    <span className="text-[#9CA3AF]">→</span>
                    <span className="bg-white px-2.5 py-1.5 rounded-lg border border-[#E5E7EB] text-[#171717]">
                      BERT (2018)
                    </span>
                  </div>
                  <p className="text-[11px] text-[#9CA3AF] mt-3 font-mono">
                    In-paper context extracted across all sections
                  </p>
                </div>
              )}

              {activeCapability.id === "projects" && (
                <div className="space-y-3">
                  <div className="bg-[#F7F8FA] p-3.5 rounded-xl border border-[#E5E7EB] flex items-center justify-between">
                    <div>
                      <p className="text-[13px] font-semibold text-[#171717]">
                        Sequence Modeling Survey
                      </p>
                      <p className="text-[11px] text-[#646873] font-mono mt-0.5">
                        12 linked papers · 4 collections
                      </p>
                    </div>
                    <span className="text-[11px] font-mono font-semibold text-[#F05A28]">
                      BibTeX / RIS
                    </span>
                  </div>
                  <div className="bg-white p-3 rounded-xl border border-[#E5E7EB] text-[12px] text-[#646873]">
                    Auto-saved Markdown + KaTeX notes attached per section
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
