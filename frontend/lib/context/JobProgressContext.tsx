"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react";
import { jobApi, type AnalysisJob } from "@/lib/api";

export interface JobProgressState {
  jobId: string;
  paperId: string;
  status: string;
  currentStep: string;
  progress: number;
  error?: string | null;
}

interface JobProgressStateContextType {
  activeJob: JobProgressState | null;
}

interface JobProgressActionsContextType {
  trackJobProgress: (job: AnalysisJob, onComplete?: () => Promise<void> | void) => Promise<void>;
  clearActiveJob: () => void;
}

const JobProgressStateContext = createContext<JobProgressStateContextType | undefined>(undefined);
const JobProgressActionsContext = createContext<JobProgressActionsContextType | undefined>(undefined);

/**
 * Isolated SSE job progress provider split into state vs. actions contexts so
 * high-frequency progress ticks only re-render progress badges—never the workspace.
 */
export function JobProgressProvider({ children }: { children: React.ReactNode }) {
  const [activeJob, setActiveJob] = useState<JobProgressState | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, []);

  const clearActiveJob = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setActiveJob(null);
  }, []);

  const trackJobProgress = useCallback(
    async (job: AnalysisJob, onComplete?: () => Promise<void> | void) => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setActiveJob({
        jobId: job.id,
        paperId: job.paper_id,
        status: job.status,
        currentStep: job.current_step,
        progress: job.progress_percentage,
      });

      try {
        await jobApi.streamEvents(
          job.id,
          (ev) => {
            if (controller.signal.aborted) return;
            setActiveJob({
              jobId: job.id,
              paperId: job.paper_id,
              status: ev.status,
              currentStep: ev.current_step,
              progress: ev.progress_percentage,
              error: ev.error_message,
            });
          },
          controller.signal
        );
      } catch {
        // Polling fallback if SSE closes early or network drops (respecting abort signal)
        for (let i = 0; i < 45; i++) {
          if (controller.signal.aborted) return;
          await new Promise((r) => setTimeout(r, 1500));
          if (controller.signal.aborted) return;
          const latest = await jobApi.getStatus(job.id).catch(() => null);
          if (!latest || controller.signal.aborted) break;
          setActiveJob({
            jobId: latest.id,
            paperId: latest.paper_id,
            status: latest.status,
            currentStep: latest.current_step,
            progress: latest.progress_percentage,
            error: latest.error_message,
          });
          if (latest.status === "COMPLETED" || latest.status === "FAILED") break;
        }
      }

      if (!controller.signal.aborted && onComplete) {
        await onComplete();
      }
    },
    []
  );

  const stateValue = useMemo<JobProgressStateContextType>(() => ({ activeJob }), [activeJob]);
  const actionsValue = useMemo<JobProgressActionsContextType>(
    () => ({ trackJobProgress, clearActiveJob }),
    [trackJobProgress, clearActiveJob]
  );

  return (
    <JobProgressActionsContext.Provider value={actionsValue}>
      <JobProgressStateContext.Provider value={stateValue}>
        {children}
      </JobProgressStateContext.Provider>
    </JobProgressActionsContext.Provider>
  );
}

export function useJobProgress() {
  const ctx = useContext(JobProgressStateContext);
  if (!ctx) throw new Error("useJobProgress must be used within JobProgressProvider");
  return ctx;
}

export function useOptionalJobProgress() {
  return useContext(JobProgressStateContext);
}

export function useJobProgressActions() {
  const ctx = useContext(JobProgressActionsContext);
  if (!ctx) throw new Error("useJobProgressActions must be used within JobProgressProvider");
  return ctx;
}