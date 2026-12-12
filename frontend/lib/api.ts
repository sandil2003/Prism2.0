export * from "./api/types";
export { ApiError, apiClient, API_BASE_URL } from "./api/httpClient";
export {
  authApi,
  profileApi,
  bankApi,
  paperApi,
  jobApi,
  resultsApi,
  projectApi,
  tagApi,
  noteApi,
  usageApi,
  apiKeyApi,
  triggerBlobDownload,
} from "./api/services";

import { authApi, paperApi, resultsApi } from "./api/services";
import type {
  AuthResponse,
  CitationItem,
  FullAnalysisResult,
  Paper,
  UserLoginData,
  UserRegistrationData,
} from "./api/types";

// Backward-compatible helpers used by existing secondary routes
export const registerUser = (data: UserRegistrationData): Promise<AuthResponse> =>
  authApi.signup(data);

export const loginUser = (data: UserLoginData): Promise<AuthResponse> =>
  authApi.login(data);

export async function fetchPapers(): Promise<Paper[]> {
  try {
    return await paperApi.list();
  } catch (err) {
    console.error("fetchPapers failed:", err);
    return [];
  }
}

export async function fetchPaperById(id: string): Promise<Paper | null> {
  try {
    return await paperApi.getById(id);
  } catch (err) {
    console.error(`fetchPaperById failed for ${id}:`, err);
    return null;
  }
}

export async function fetchPaperCitations(paperId: string): Promise<CitationItem[]> {
  try {
    return await paperApi.getCitations(paperId);
  } catch (err) {
    console.error(`fetchPaperCitations failed for ${paperId}:`, err);
    return [];
  }
}

export async function fetchAnalysisResults(paperId: string): Promise<FullAnalysisResult | null> {
  try {
    return await resultsApi.get(paperId);
  } catch (err) {
    console.error(`fetchAnalysisResults failed for ${paperId}:`, err);
    return null;
  }
}

export async function uploadPaperFile(
  file: File,
  folderId?: string | null
): Promise<{ id: string; paper_id: string; status: string }> {
  return paperApi.upload(file, folderId);
}
