"use client";

import { useEffect, useRef, useState } from "react";
import { useUsageSummary } from "@/lib/api/hooks";
import type { UsageWindow } from "@/lib/api/types";
import { useOptionalJobProgress } from "@/lib/context/JobProgressContext";
import { useOptionalPaperContext } from "@/lib/context/PaperContext";
import PrismIcon from "@/components/ui/PrismIcon";

interface UsageSidePanelProps {
  isOpen: boolean;
  onClose: () => void;
}

const TIME_WINDOWS: ReadonlyArray<{ value: UsageWindow; label: string }> = [
  { value: "15m", label: "15m" },
  { value: "1h", label: "1h" },
  { value: "24h", label: "24h" },
  { value: "7d", label: "7d" },
  { value: "all", label: "All" },
];

function formatCompactCount(value: number): string {
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(2)}M`;
  if (value >= 1_000) return `${(value / 1_000).toFixed(1)}K`;
  return value.toLocaleString("en-US");
}

function formatUtcMinute(isoMinute: string): string {
  const match = isoMinute.match(/T(\d{2}:\d{2})/);
  return match ? `${match[1]} UTC` : isoMinute;
}

function formatTimestamp(isoString: string): string {
  const dt = new Date(isoString);
  if (Number.isNaN(dt.getTime())) return isoString;
  return dt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export default function UsageSidePanel({ isOpen, onClose }: UsageSidePanelProps) {
  const paperContext = useOptionalPaperContext();
  const jobContext = useOptionalJobProgress();

  const selectedPaper = paperContext?.selectedPaper ?? null;
  const activeJobStatus = jobContext?.activeJob?.status ?? null;

  const [timeWindow, setTimeWindow] = useState<UsageWindow>("24h");
  const [scope, setScope] = useState<"workspace" | "paper">("workspace");
  const prevJobStatusRef = useRef<string | null>(null);

  const effectivePaperId = scope === "paper" && selectedPaper ? selectedPaper.id : null;

  const { data, error, isLoading, isValidating, mutate } = useUsageSummary(
    timeWindow,
    effectivePaperId,
    isOpen
  );

  // Immediately refresh usage telemetry when an analysis job finishes while the panel is open
  useEffect(() => {
    const prev = prevJobStatusRef.current;
    prevJobStatusRef.current = activeJobStatus;
    if (
      isOpen &&
      activeJobStatus &&
      activeJobStatus !== prev &&
      (activeJobStatus === "COMPLETED" || activeJobStatus === "FAILED")
    ) {
      void mutate();
    }
  }, [activeJobStatus, isOpen, mutate]);

  useEffect(() => {
    if (!isOpen) return;
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const maxBucketRequests = Math.max(
    1,
    ...(data?.rpm_timeline.map((bucket) => bucket.requests) ?? [1])
  );
  const inputSharePct =
    data && data.total_tokens > 0
      ? Math.round((data.input_tokens / data.total_tokens) * 100)
      : 50;
  const quotaPct =
    data && data.daily_analyses_limit > 0
      ? Math.min(100, Math.round((data.daily_analyses_used / data.daily_analyses_limit) * 100))
      : 0;

  return (
    <>
      <div
        data-testid="usage-backdrop"
        onClick={onClose}
        className="fixed inset-0 top-[72px] bg-[#161B26]/15 backdrop-blur-[1px] z-40"
      />

      <aside
        id="usage-side-panel"
        data-testid="usage-side-panel"
        role="dialog"
        aria-label="Token Usage and RPM"
        className="fixed right-0 top-[72px] bottom-0 h-[calc(100dvh-72px)] w-full sm:w-[440px] bg-white border-l border-[#E8E6DF] shadow-2xl z-50 flex flex-col font-sans"
      >
        <div className="h-[3px] w-full prism-hairline shrink-0" />

        {/* Header */}
        <div className="px-4 sm:px-6 py-4 border-b border-[#E8E6DF] flex items-center justify-between gap-3 shrink-0">
          <div>
            <div className="flex items-center gap-2.5">
              <h2 className="font-editorial text-lg font-semibold text-[#161B26]">
                Token Usage &amp; RPM
              </h2>
              <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-[#EDFBF3] text-[#0A5C36] border border-[#B6EBD0]">
                <span className="w-1.5 h-1.5 rounded-full bg-[#1EB36E] animate-pulse" />
                Live • 10s
              </span>
            </div>
            <p className="text-[13px] text-[#4A5468]">
              LLM token consumption &amp; rolling requests per minute
            </p>
          </div>

          <div className="flex items-center gap-1.5 shrink-0">
            <button
              data-testid="usage-refresh-btn"
              type="button"
              onClick={() => void mutate()}
              title="Refresh usage metrics"
              className="p-2 rounded-xl text-[#4A5468] hover:text-[#161B26] hover:bg-[#FAF9F6] cursor-pointer transition-colors"
            >
              <PrismIcon
                name="refresh"
                size={18}
                className={isValidating ? "animate-spin text-[#248FAD]" : ""}
              />
            </button>
            <button
              data-testid="usage-close-btn"
              type="button"
              onClick={onClose}
              aria-label="Close usage panel"
              className="p-2 rounded-xl text-[#4A5468] hover:text-[#161B26] hover:bg-[#FAF9F6] cursor-pointer transition-colors"
            >
              <PrismIcon name="close" size={20} />
            </button>
          </div>
        </div>

        {/* Time Window & Scope Controls */}
        <div className="px-4 sm:px-6 py-3.5 bg-[#FAF9F6] border-b border-[#E8E6DF] space-y-2.5 shrink-0">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1 bg-white border border-[#E8E6DF] rounded-full p-1">
              {TIME_WINDOWS.map((w) => {
                const active = timeWindow === w.value;
                return (
                  <button
                    key={w.value}
                    data-testid={`usage-window-${w.value}`}
                    type="button"
                    onClick={() => setTimeWindow(w.value)}
                    className={`px-3 py-1 rounded-full text-[12px] font-semibold transition-colors cursor-pointer ${
                      active
                        ? "bg-[#161B26] text-white"
                        : "text-[#4A5468] hover:text-[#161B26]"
                    }`}
                  >
                    {w.label}
                  </button>
                );
              })}
            </div>

            {data && (
              <span className="text-[11px] font-mono text-[#596377]">
                {formatTimestamp(data.generated_at)}
              </span>
            )}
          </div>

          {selectedPaper && (
            <div className="flex items-center gap-2">
              <button
                data-testid="usage-scope-workspace"
                type="button"
                onClick={() => setScope("workspace")}
                className={`px-3 py-1 rounded-full text-[12px] font-semibold border transition-colors cursor-pointer ${
                  scope === "workspace"
                    ? "bg-[#ECF8FC] border-[#B6E2EF] text-[#14667D]"
                    : "bg-white border-[#E8E6DF] text-[#4A5468] hover:text-[#161B26]"
                }`}
              >
                All Workspace
              </button>
              <button
                data-testid="usage-scope-paper"
                type="button"
                onClick={() => setScope("paper")}
                className={`px-3 py-1 rounded-full text-[12px] font-semibold border transition-colors cursor-pointer truncate max-w-[230px] ${
                  scope === "paper"
                    ? "bg-[#ECF8FC] border-[#B6E2EF] text-[#14667D]"
                    : "bg-white border-[#E8E6DF] text-[#4A5468] hover:text-[#161B26]"
                }`}
                title={selectedPaper.title}
              >
                Active Paper
              </button>
            </div>
          )}
        </div>

        {/* Scrollable Content */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-5">
          {error && (
            <div
              data-testid="usage-error-state"
              className="p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] flex items-center justify-between gap-3"
            >
              <div className="flex items-center gap-2.5 text-[13px] text-[#931338]">
                <PrismIcon name="error" size={18} className="text-[#BF1E4B]" />
                <span>Could not load token usage metrics.</span>
              </div>
              <button
                type="button"
                onClick={() => void mutate()}
                className="px-3.5 py-1.5 rounded-full bg-[#BF1E4B] text-white text-[12px] font-semibold cursor-pointer shrink-0"
              >
                Retry
              </button>
            </div>
          )}

          {isLoading && !data ? (
            <div data-testid="usage-loading-state" className="space-y-4 animate-pulse">
              <div className="grid grid-cols-2 gap-3">
                {[0, 1, 2, 3].map((idx) => (
                  <div key={idx} className="h-24 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF]" />
                ))}
              </div>
              <div className="h-32 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF]" />
              <div className="h-36 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF]" />
            </div>
          ) : data ? (
            <>
              {/* 2x2 KPI Grid */}
              <div className="grid grid-cols-2 gap-3">
                {/* Current RPM (Cerulean) */}
                <div className="p-4 rounded-2xl border border-[#B6E2EF] bg-[#ECF8FC]/60">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[12px] font-semibold text-[#14667D]">Current RPM</span>
                    <PrismIcon name="gauge" size={16} className="text-[#248FAD]" />
                  </div>
                  <p
                    data-testid="usage-current-rpm"
                    className="text-2xl font-bold font-mono text-[#161B26]"
                  >
                    {data.current_rpm}
                  </p>
                  <p className="text-[12px] text-[#4A5468] mt-1 font-mono">
                    Peak {data.peak_rpm} • Avg {data.average_rpm.toFixed(2)}/m
                  </p>
                </div>

                {/* Total Tokens (Ruby) */}
                <div className="p-4 rounded-2xl border border-[#F3C4D3] bg-[#FDF1F5]/60">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[12px] font-semibold text-[#931338]">Total Tokens</span>
                    <PrismIcon name="cpu" size={16} className="text-[#BF1E4B]" />
                  </div>
                  <p
                    data-testid="usage-total-tokens"
                    title={data.total_tokens.toLocaleString("en-US")}
                    className="text-2xl font-bold font-mono text-[#161B26]"
                  >
                    {formatCompactCount(data.total_tokens)}
                  </p>
                  <div className="mt-2 h-1.5 w-full rounded-full bg-white overflow-hidden flex">
                    <div
                      className="h-full bg-[#D89617]"
                      style={{ width: `${inputSharePct}%` }}
                      title={`Input: ${data.input_tokens.toLocaleString("en-US")}`}
                    />
                    <div
                      className="h-full bg-[#1EB36E]"
                      style={{ width: `${100 - inputSharePct}%` }}
                      title={`Output: ${data.output_tokens.toLocaleString("en-US")}`}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-[#4A5468] mt-1.5 font-mono">
                    <span data-testid="usage-input-tokens">In {formatCompactCount(data.input_tokens)}</span>
                    <span data-testid="usage-output-tokens">Out {formatCompactCount(data.output_tokens)}</span>
                  </div>
                </div>

                {/* LLM Requests (Obsidian / Gold) */}
                <div className="p-4 rounded-2xl border border-[#E8E6DF] bg-[#FAF9F6]">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[12px] font-semibold text-[#4A5468]">LLM Requests</span>
                    <PrismIcon name="clock" size={16} className="text-[#D89617]" />
                  </div>
                  <div className="flex items-baseline gap-2">
                    <p
                      data-testid="usage-total-requests"
                      className="text-2xl font-bold font-mono text-[#161B26]"
                    >
                      {data.total_requests}
                    </p>
                    {data.failed_requests > 0 && (
                      <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-[#FDF1F5] text-[#931338]">
                        {data.failed_requests} failed
                      </span>
                    )}
                  </div>
                  <p className="text-[12px] text-[#4A5468] mt-1 font-mono">
                    Avg latency {data.avg_latency_seconds.toFixed(2)}s
                  </p>
                </div>

                {/* Daily Analysis Quota (Emerald) */}
                <div className="p-4 rounded-2xl border border-[#B6EBD0] bg-[#EDFBF3]/60">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[12px] font-semibold text-[#0A5C36]">Daily Quota</span>
                    <PrismIcon name="activity" size={16} className="text-[#1EB36E]" />
                  </div>
                  <p
                    data-testid="usage-daily-quota"
                    className="text-2xl font-bold font-mono text-[#161B26]"
                  >
                    {data.daily_analyses_used}
                    <span className="text-[14px] font-normal text-[#4A5468]">
                      /{data.daily_analyses_limit}
                    </span>
                  </p>
                  <div className="mt-2 h-1.5 w-full rounded-full bg-white overflow-hidden">
                    <div
                      className="h-full bg-[#1EB36E] transition-all"
                      style={{ width: `${quotaPct}%` }}
                    />
                  </div>
                </div>
              </div>

              {/* 15-Minute RPM Timeline */}
              <div className="p-4 rounded-2xl border border-[#E8E6DF] bg-[#FAF9F6]/70">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-[13px] font-semibold text-[#161B26]">
                    Last 15 Minutes (RPM)
                  </h3>
                  <span className="text-[11px] font-mono text-[#596377]">
                    Peak {Math.max(0, ...data.rpm_timeline.map((b) => b.requests))} req/min
                  </span>
                </div>
                <div
                  data-testid="usage-rpm-chart"
                  className="h-24 flex items-end gap-1.5 pt-2"
                  aria-label="15-minute requests per minute chart"
                >
                  {data.rpm_timeline.map((bucket) => {
                    const heightPct =
                      bucket.requests > 0
                        ? Math.max(16, Math.round((bucket.requests / maxBucketRequests) * 100))
                        : 8;
                    return (
                      <div
                        key={bucket.minute_utc}
                        data-testid="usage-rpm-bar"
                        title={`${formatUtcMinute(bucket.minute_utc)} — ${bucket.requests} req · ${bucket.tokens.toLocaleString("en-US")} tokens`}
                        className="flex-1 h-full flex items-end group"
                      >
                        <div
                          className={`w-full rounded-t-md transition-all ${
                            bucket.requests > 0
                              ? "bg-[#248FAD] group-hover:bg-[#14667D]"
                              : "bg-[#E8E6DF]"
                          }`}
                          style={{ height: `${heightPct}%` }}
                        />
                      </div>
                    );
                  })}
                </div>
                <div className="flex items-center justify-between text-[11px] font-mono text-[#596377] mt-2">
                  <span>15m ago</span>
                  <span>Now</span>
                </div>
              </div>

              {data.total_requests === 0 ? (
                <div
                  data-testid="usage-empty-state"
                  className="py-10 px-4 text-center rounded-2xl border border-dashed border-[#E8E6DF] bg-[#FAF9F6]/50"
                >
                  <PrismIcon name="activity" size={28} className="text-[#248FAD] mb-2" />
                  <p className="font-editorial text-base font-semibold text-[#161B26]">
                    No LLM calls in this window
                  </p>
                  <p className="text-[13px] text-[#4A5468] mt-1">
                    Upload or regenerate a paper to observe live token usage and RPM telemetry.
                  </p>
                </div>
              ) : (
                <>
                  {/* Breakdown by Agent & Model */}
                  <div className="space-y-2.5">
                    <h3 className="text-[13px] font-semibold text-[#161B26]">
                      By Agent &amp; Model
                    </h3>
                    <div className="space-y-2">
                      {data.breakdown_by_agent.map((item) => (
                        <div
                          key={`${item.agent_name}-${item.model_name}`}
                          className="p-3.5 rounded-2xl border border-[#E8E6DF] bg-white flex items-center justify-between gap-3"
                        >
                          <div className="min-w-0">
                            <p className="text-[13px] font-semibold text-[#161B26] truncate">
                              {item.agent_name}
                            </p>
                            <p className="text-[11px] font-mono text-[#596377] truncate">
                              {item.model_name} • {item.request_count} req • {item.avg_latency_seconds.toFixed(2)}s avg
                            </p>
                          </div>
                          <div className="text-right shrink-0">
                            <p className="text-[13px] font-bold font-mono text-[#161B26]">
                              {formatCompactCount(item.total_tokens)}
                            </p>
                            <p className="text-[11px] font-mono text-[#4A5468]">
                              {formatCompactCount(item.input_tokens)} / {formatCompactCount(item.output_tokens)}
                            </p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Recent LLM Requests */}
                  <div className="space-y-2.5">
                    <h3 className="text-[13px] font-semibold text-[#161B26]">
                      Recent LLM Calls
                    </h3>
                    <div className="space-y-2">
                      {data.recent_runs.map((run) => (
                        <div
                          key={run.id}
                          className="p-3.5 rounded-2xl border border-[#E8E6DF] bg-[#FAF9F6]/60 space-y-1.5"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-[13px] font-semibold text-[#161B26] truncate">
                              {run.paper_title || "Deleted Paper"}
                            </span>
                            <span
                              className={`text-[11px] font-semibold px-2 py-0.5 rounded-full shrink-0 ${
                                run.status === "COMPLETED"
                                  ? "bg-[#EDFBF3] text-[#0A5C36]"
                                  : "bg-[#FDF1F5] text-[#931338]"
                              }`}
                            >
                              {run.status}
                            </span>
                          </div>
                          <div className="flex items-center justify-between text-[11px] font-mono text-[#4A5468]">
                            <span className="truncate">
                              {run.agent_name} ({run.model_name})
                            </span>
                            <span className="shrink-0 ml-2">
                              {formatCompactCount(run.total_tokens)} tok • {run.latency_seconds.toFixed(2)}s
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </>
          ) : null}
        </div>
      </aside>
    </>
  );
}
