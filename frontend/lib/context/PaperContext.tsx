"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  fetchPaperById,
  fetchPapers,
  jobApi,
  paperApi,
  type AnalysisJob,
  type Paper,
} from "@/lib/api";
import { useAuth } from "./AuthContext";

interface JobProgressState {
  jobId: string;
  paperId: string;
  status: string;
  currentStep: string;
  progress: number;
  error?: string | null;
}

interface PaperContextType {
  papers: Paper[];
  selectedPaperId: string | null;
  selectedPaper: Paper | null;
  isLoading: boolean;
  isUploading: boolean;
  activeJob: JobProgressState | null;
  selectPaper: (id: string) => void;
  clearSelectedPaper: () => void;
  refreshPapers: () => Promise<Paper[]>;
  uploadPaper: (file: File, folderId?: string | null) => Promise<AnalysisJob>;
  importPaper: (source: string, folderId?: string | null) => Promise<AnalysisJob>;
  movePaper: (paperId: string, folderId: string | null) => Promise<Paper>;
  deletePaper: (paperId: string) => Promise<void>;
}

const PaperContext = createContext<PaperContextType | undefined>(undefined);
const LOCAL_STORAGE_KEY = "prism_selected_paper_id";

export function PaperProvider({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isAuthLoading } = useAuth();
  const [papers, setPapers] = useState<Paper[]>([]);
  const [selectedPaperId, setSelectedPaperId] = useState<string | null>(null);
  const [selectedPaper, setSelectedPaper] = useState<Paper | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [activeJob, setActiveJob] = useState<JobProgressState | null>(null);

  const selectPaper = useCallback(
    (id: string) => {
      setSelectedPaperId(id);
      if (typeof window !== "undefined") {
        localStorage.setItem(LOCAL_STORAGE_KEY, id);
      }
      const found = papers.find((p) => p.id === id);
      if (found) {
        setSelectedPaper(found);
      } else {
        fetchPaperById(id).then((p) => {
          if (p) setSelectedPaper(p);
        });
      }
    },
    [papers]
  );

  const refreshPapers = useCallback(async () => {
    if (!isAuthenticated) {
      setPapers([]);
      setSelectedPaper(null);
      setIsLoading(false);
      return [];
    }
    setIsLoading(true);
    try {
      const fetched = await fetchPapers();
      setPapers(fetched);

      const storedId = typeof window !== "undefined" ? localStorage.getItem(LOCAL_STORAGE_KEY) : null;
      const targetId = selectedPaperId || storedId;
      const matched = targetId ? fetched.find((p) => p.id === targetId) : undefined;

      if (matched) {
        setSelectedPaperId(matched.id);
        setSelectedPaper(matched);
      } else if (fetched.length > 0) {
        setSelectedPaperId(fetched[0].id);
        setSelectedPaper(fetched[0]);
        if (typeof window !== "undefined") {
          localStorage.setItem(LOCAL_STORAGE_KEY, fetched[0].id);
        }
      } else {
        setSelectedPaperId(null);
        setSelectedPaper(null);
      }
      return fetched;
    } finally {
      setIsLoading(false);
    }
  }, [isAuthenticated, selectedPaperId]);

  useEffect(() => {
    if (isAuthLoading) return;
    const timer = setTimeout(() => {
      void refreshPapers();
    }, 0);
    return () => clearTimeout(timer);
  }, [isAuthLoading, isAuthenticated]); // eslint-disable-line react-hooks/exhaustive-deps

  const clearSelectedPaper = useCallback(() => {
    setSelectedPaperId(null);
    setSelectedPaper(null);
    if (typeof window !== "undefined") {
      localStorage.removeItem(LOCAL_STORAGE_KEY);
    }
  }, []);

  const trackJobProgress = useCallback(
    async (job: AnalysisJob) => {
      setActiveJob({
        jobId: job.id,
        paperId: job.paper_id,
        status: job.status,
        currentStep: job.current_step,
        progress: job.progress_percentage,
      });

      try {
        await jobApi.streamEvents(job.id, (ev) => {
          setActiveJob({
            jobId: job.id,
            paperId: job.paper_id,
            status: ev.status,
            currentStep: ev.current_step,
            progress: ev.progress_percentage,
            error: ev.error_message,
          });
        });
      } catch {
        // Polling fallback if SSE stream closes early
        for (let i = 0; i < 45; i++) {
          await new Promise((r) => setTimeout(r, 1500));
          const latest = await jobApi.getStatus(job.id).catch(() => null);
          if (!latest) break;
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
      await refreshPapers();
    },
    [refreshPapers]
  );

  const uploadPaper = useCallback(
    async (file: File, folderId?: string | null): Promise<AnalysisJob> => {
      setIsUploading(true);
      try {
        const job = await paperApi.upload(file, folderId);
        await refreshPapers();
        selectPaper(job.paper_id);
        void trackJobProgress(job);
        return job;
      } finally {
        setIsUploading(false);
      }
    },
    [refreshPapers, selectPaper, trackJobProgress]
  );

  const importPaper = useCallback(
    async (source: string, folderId?: string | null): Promise<AnalysisJob> => {
      setIsUploading(true);
      try {
        const job = await paperApi.importBySource(source, folderId);
        await refreshPapers();
        selectPaper(job.paper_id);
        void trackJobProgress(job);
        return job;
      } finally {
        setIsUploading(false);
      }
    },
    [refreshPapers, selectPaper, trackJobProgress]
  );

  const movePaper = useCallback(
    async (paperId: string, folderId: string | null) => {
      const updated = await paperApi.move(paperId, folderId);
      setPapers((prev) => prev.map((p) => (p.id === paperId ? updated : p)));
      if (selectedPaperId === paperId) setSelectedPaper(updated);
      return updated;
    },
    [selectedPaperId]
  );

  const deletePaper = useCallback(
    async (paperId: string) => {
      await paperApi.remove(paperId);
      setPapers((prev) => prev.filter((p) => p.id !== paperId));
      if (selectedPaperId === paperId) clearSelectedPaper();
    },
    [clearSelectedPaper, selectedPaperId]
  );

  return (
    <PaperContext.Provider
      value={{
        papers,
        selectedPaperId,
        selectedPaper,
        isLoading,
        isUploading,
        activeJob,
        selectPaper,
        clearSelectedPaper,
        refreshPapers,
        uploadPaper,
        importPaper,
        movePaper,
        deletePaper,
      }}
    >
      {children}
    </PaperContext.Provider>
  );
}

export function usePaperContext() {
  const context = useContext(PaperContext);
  if (!context) throw new Error("usePaperContext must be used within a PaperProvider");
  return context;
}

export function useOptionalPaperContext() {
  return useContext(PaperContext);
}
