"use client";

import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useSWRConfig } from "swr";
import { paperApi, type AnalysisJob, type Paper } from "@/lib/api";
import { SWR_KEYS, usePapers } from "@/lib/api/hooks";
import { useAuth } from "./AuthContext";
import { useJobProgressActions } from "./JobProgressContext";

interface PaperContextType {
  papers: Paper[];
  selectedPaperId: string | null;
  selectedPaper: Paper | null;
  isLoading: boolean;
  isUploading: boolean;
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
  const { trackJobProgress } = useJobProgressActions();
  const { mutate: globalMutate } = useSWRConfig();

  const { data: fetchedPapers, isLoading: swrLoading, mutate: mutatePapers } = usePapers(
    !isAuthLoading && isAuthenticated
  );

  const papers = useMemo(() => fetchedPapers ?? [], [fetchedPapers]);
  const [selectedPaperId, setSelectedPaperId] = useState<string | null>(() => {
    if (typeof window === "undefined") return null;
    return localStorage.getItem(LOCAL_STORAGE_KEY);
  });
  const [fallbackSelectedPaper, setFallbackSelectedPaper] = useState<Paper | null>(null);
  const [isUploading, setIsUploading] = useState(false);

  // Derive selectedPaper cleanly from SWR cache without redundant setState loops
  const resolvedPaperId = useMemo(() => {
    if (selectedPaperId && papers.some((p) => p.id === selectedPaperId)) {
      return selectedPaperId;
    }
    if (selectedPaperId && fallbackSelectedPaper?.id === selectedPaperId) {
      return selectedPaperId;
    }
    return papers[0]?.id ?? null;
  }, [selectedPaperId, papers, fallbackSelectedPaper]);

  const selectedPaper = useMemo(() => {
    if (!resolvedPaperId) return null;
    return (
      papers.find((p) => p.id === resolvedPaperId) ??
      (fallbackSelectedPaper?.id === resolvedPaperId ? fallbackSelectedPaper : null)
    );
  }, [resolvedPaperId, papers, fallbackSelectedPaper]);

  useEffect(() => {
    if (typeof window !== "undefined" && resolvedPaperId) {
      localStorage.setItem(LOCAL_STORAGE_KEY, resolvedPaperId);
    }
  }, [resolvedPaperId]);

  const selectPaper = useCallback(
    (id: string) => {
      setSelectedPaperId(id);
      if (typeof window !== "undefined") {
        localStorage.setItem(LOCAL_STORAGE_KEY, id);
      }
      if (!papers.some((p) => p.id === id)) {
        paperApi
          .getById(id)
          .then((p) => setFallbackSelectedPaper(p))
          .catch(() => undefined);
      }
    },
    [papers]
  );

  const clearSelectedPaper = useCallback(() => {
    setSelectedPaperId(null);
    setFallbackSelectedPaper(null);
    if (typeof window !== "undefined") {
      localStorage.removeItem(LOCAL_STORAGE_KEY);
    }
  }, []);

  const refreshPapers = useCallback(async () => {
    if (!isAuthenticated) return [];
    const updated = await mutatePapers();
    return updated ?? [];
  }, [isAuthenticated, mutatePapers]);

  const uploadPaper = useCallback(
    async (file: File, folderId?: string | null): Promise<AnalysisJob> => {
      setIsUploading(true);
      try {
        const job = await paperApi.upload(file, folderId);
        await Promise.all([mutatePapers(), globalMutate(SWR_KEYS.folderTree)]);
        selectPaper(job.paper_id);
        void trackJobProgress(job, async () => {
          await Promise.all([
            mutatePapers(),
            globalMutate(SWR_KEYS.result(job.paper_id)),
            globalMutate(SWR_KEYS.folderTree),
          ]);
        });
        return job;
      } finally {
        setIsUploading(false);
      }
    },
    [mutatePapers, globalMutate, selectPaper, trackJobProgress]
  );

  const importPaper = useCallback(
    async (source: string, folderId?: string | null): Promise<AnalysisJob> => {
      setIsUploading(true);
      try {
        const job = await paperApi.importBySource(source, folderId);
        await Promise.all([mutatePapers(), globalMutate(SWR_KEYS.folderTree)]);
        selectPaper(job.paper_id);
        void trackJobProgress(job, async () => {
          await Promise.all([
            mutatePapers(),
            globalMutate(SWR_KEYS.result(job.paper_id)),
            globalMutate(SWR_KEYS.folderTree),
          ]);
        });
        return job;
      } finally {
        setIsUploading(false);
      }
    },
    [mutatePapers, globalMutate, selectPaper, trackJobProgress]
  );

  const movePaper = useCallback(
    async (paperId: string, folderId: string | null) => {
      const updated = await paperApi.move(paperId, folderId);
      await Promise.all([
        mutatePapers(
          (prev) => (prev ? prev.map((p) => (p.id === paperId ? updated : p)) : [updated]),
          { revalidate: false }
        ),
        globalMutate(SWR_KEYS.folderTree),
      ]);
      return updated;
    },
    [mutatePapers, globalMutate]
  );

  const deletePaper = useCallback(
    async (paperId: string) => {
      await paperApi.remove(paperId);
      await Promise.all([
        mutatePapers(
          (prev) => (prev ? prev.filter((p) => p.id !== paperId) : []),
          { revalidate: false }
        ),
        globalMutate(SWR_KEYS.folderTree),
      ]);
      if (resolvedPaperId === paperId) {
        clearSelectedPaper();
      }
    },
    [mutatePapers, globalMutate, resolvedPaperId, clearSelectedPaper]
  );

  const value = useMemo<PaperContextType>(
    () => ({
      papers,
      selectedPaperId: resolvedPaperId,
      selectedPaper,
      isLoading: swrLoading,
      isUploading,
      selectPaper,
      clearSelectedPaper,
      refreshPapers,
      uploadPaper,
      importPaper,
      movePaper,
      deletePaper,
    }),
    [
      papers,
      resolvedPaperId,
      selectedPaper,
      swrLoading,
      isUploading,
      selectPaper,
      clearSelectedPaper,
      refreshPapers,
      uploadPaper,
      importPaper,
      movePaper,
      deletePaper,
    ]
  );

  return <PaperContext.Provider value={value}>{children}</PaperContext.Provider>;
}

export function usePaperContext() {
  const context = useContext(PaperContext);
  if (!context) throw new Error("usePaperContext must be used within a PaperProvider");
  return context;
}

export function useOptionalPaperContext() {
  return useContext(PaperContext);
}