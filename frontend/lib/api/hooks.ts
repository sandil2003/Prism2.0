"use client";

import useSWR from "swr";
import {
  apiKeyApi,
  bankApi,
  paperApi,
  projectApi,
  resultsApi,
  tagApi,
  usageApi,
} from "./services";
import type {
  CitationItem,
  FolderTreeResponse,
  FullAnalysisResult,
  Paper,
  ResearchProject,
  Tag,
  UsageSummary,
  UsageWindow,
  UserApiKeysSummary,
} from "./types";

export const SWR_KEYS = {
  papers: "/papers",
  paper: (id: string) => `/papers/${id}`,
  result: (id: string) => `/results/${id}`,
  citations: (id: string) => `/papers/${id}/citations`,
  folderTree: "/bank/folders",
  projects: "/projects",
  tags: "/tags",
  usageSummary: (window: UsageWindow, paperId?: string | null) =>
    paperId ? `/usage/summary?window=${window}&paper_id=${paperId}` : `/usage/summary?window=${window}`,
  apiKeys: "/settings/api-keys",
} as const;

export function usePapers(enabled = true) {
  return useSWR<Paper[]>(enabled ? SWR_KEYS.papers : null, () => paperApi.list());
}

export function usePaper(paperId: string | null | undefined, fallbackPaper?: Paper | null) {
  return useSWR<Paper | null>(
    paperId ? SWR_KEYS.paper(paperId) : null,
    () => (paperId ? paperApi.getById(paperId).catch(() => null) : Promise.resolve(null)),
    fallbackPaper ? { fallbackData: fallbackPaper } : undefined
  );
}

export function useAnalysisResult(paperId: string | null | undefined) {
  return useSWR<FullAnalysisResult | null>(
    paperId ? SWR_KEYS.result(paperId) : null,
    () => (paperId ? resultsApi.get(paperId).catch(() => null) : Promise.resolve(null))
  );
}

export function usePaperCitations(paperId: string | null | undefined) {
  return useSWR<CitationItem[]>(
    paperId ? SWR_KEYS.citations(paperId) : null,
    () => (paperId ? paperApi.getCitations(paperId).catch(() => []) : Promise.resolve([]))
  );
}

export function useFolderTree(enabled = true) {
  return useSWR<FolderTreeResponse>(
    enabled ? SWR_KEYS.folderTree : null,
    () => bankApi.getFolderTree()
  );
}

export function useProjects(enabled = true) {
  return useSWR<ResearchProject[]>(
    enabled ? SWR_KEYS.projects : null,
    () => projectApi.list()
  );
}

export function useTags(enabled = true) {
  return useSWR<Tag[]>(enabled ? SWR_KEYS.tags : null, () => tagApi.list());
}

export function useUsageSummary(
  window: UsageWindow,
  paperId: string | null | undefined,
  enabled = true
) {
  return useSWR<UsageSummary>(
    enabled ? SWR_KEYS.usageSummary(window, paperId) : null,
    () => usageApi.getSummary(window, paperId),
    { refreshInterval: enabled ? 10_000 : 0 }
  );
}

export function useApiKeySettings(enabled = true) {
  return useSWR<UserApiKeysSummary>(
    enabled ? SWR_KEYS.apiKeys : null,
    () => apiKeyApi.getSettings()
  );
}