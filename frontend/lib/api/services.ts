import { apiClient } from "./httpClient";
import type {
  AnalysisJob,
  AuthMeResponse,
  AuthResponse,
  BackgroundProfile,
  CitationItem,
  FolderDeleteImpact,
  FolderResponse,
  FolderTreeResponse,
  FullAnalysisResult,
  LLMProviderType,
  NoteTemplate,
  OnboardingPayload,
  Paper,
  PaperNote,
  PaperSectionItem,
  PriorityLevel,
  ProjectCollection,
  ProjectPaper,
  ReadingStatus,
  RegenerationResponse,
  ResearchProject,
  Tag,
  TemplateField,
  UsageSummary,
  UsageWindow,
  UserApiKeyItem,
  UserApiKeysSummary,
  UserApiKeyTestPayload,
  UserApiKeyTestResponse,
  UserApiKeyUpsertPayload,
  UserLoginData,
  UserRegistrationData,
} from "./types";

export const authApi = {
  async signup(data: UserRegistrationData): Promise<AuthResponse> {
    const res = await apiClient.request<AuthResponse>("/auth/signup", {
      method: "POST",
      body: JSON.stringify(data),
    });
    apiClient.setSession(res.access_token, res.user);
    return res;
  },

  async login(data: UserLoginData): Promise<AuthResponse> {
    const res = await apiClient.request<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(data),
    });
    apiClient.setSession(res.access_token, res.user);
    return res;
  },

  async logout(): Promise<void> {
    try {
      await apiClient.request<void>("/auth/logout", { method: "POST" });
    } finally {
      apiClient.clearSession();
    }
  },

  async me(): Promise<AuthMeResponse> {
    return apiClient.request<AuthMeResponse>("/auth/me");
  },
};

export const profileApi = {
  getBackground(): Promise<BackgroundProfile> {
    return apiClient.request<BackgroundProfile>("/profile/background");
  },

  submitOnboarding(data: OnboardingPayload): Promise<BackgroundProfile> {
    return apiClient.request<BackgroundProfile>("/profile/onboarding", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  updateBackground(data: Partial<OnboardingPayload>): Promise<BackgroundProfile> {
    return apiClient.request<BackgroundProfile>("/profile/background", {
      method: "PUT",
      body: JSON.stringify(data),
    });
  },
};

export const bankApi = {
  getFolderTree(): Promise<FolderTreeResponse> {
    return apiClient.request<FolderTreeResponse>("/bank/folders");
  },

  createFolder(payload: {
    name: string;
    folder_type: "TOPIC" | "YEAR";
    parent_id?: string | null;
  }): Promise<FolderResponse> {
    return apiClient.request<FolderResponse>("/bank/folders", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  renameFolder(folderId: string, name: string): Promise<FolderResponse> {
    return apiClient.request<FolderResponse>(`/bank/folders/${folderId}`, {
      method: "PATCH",
      body: JSON.stringify({ name }),
    });
  },

  deleteFolder(
    folderId: string,
    mode: "check" | "move_to_unfiled" | "delete_papers" = "check"
  ): Promise<FolderDeleteImpact> {
    return apiClient.request<FolderDeleteImpact>(`/bank/folders/${folderId}?mode=${mode}`, {
      method: "DELETE",
    });
  },

  getFolderPapers(folderId: string, search?: string): Promise<Paper[]> {
    const qs = search ? `?search=${encodeURIComponent(search)}` : "";
    return apiClient.request<Paper[]>(`/bank/folders/${folderId}/papers${qs}`);
  },

  getUnfiledPapers(search?: string): Promise<Paper[]> {
    const qs = search ? `?search=${encodeURIComponent(search)}` : "";
    return apiClient.request<Paper[]>(`/bank/unfiled${qs}`);
  },
};

export const paperApi = {
  list(): Promise<Paper[]> {
    return apiClient.request<Paper[]>("/papers/");
  },

  getById(paperId: string): Promise<Paper> {
    return apiClient.request<Paper>(`/papers/${paperId}`);
  },

  async upload(file: File, folderId?: string | null): Promise<AnalysisJob> {
    if (process.env.NEXT_PUBLIC_DIRECT_UPLOAD === "true") {
      const presigned = await apiClient.request<{
        upload_url: string;
        object_key: string;
        expires_in_seconds: number;
      }>("/papers/upload-url", {
        method: "POST",
        body: JSON.stringify({
          filename: file.name || "paper.pdf",
          content_type: file.type || "application/pdf",
          file_size_bytes: file.size,
        }),
      });

      const putRes = await fetch(presigned.upload_url, {
        method: "PUT",
        headers: { "Content-Type": file.type || "application/pdf" },
        body: file,
      });
      if (!putRes.ok) {
        throw new Error(`Direct upload failed with status ${putRes.status}`);
      }

      return apiClient.request<AnalysisJob>("/papers/confirm-upload", {
        method: "POST",
        body: JSON.stringify({
          object_key: presigned.object_key,
          filename: file.name || "paper.pdf",
          folder_id: folderId || null,
        }),
      });
    }

    const formData = new FormData();
    formData.append("file", file);
    if (folderId) {
      formData.append("folder_id", folderId);
    }
    return apiClient.request<AnalysisJob>("/papers/upload", {
      method: "POST",
      body: formData,
    });
  },

  importBySource(source: string, folderId?: string | null): Promise<AnalysisJob> {
    return apiClient.request<AnalysisJob>("/papers/import", {
      method: "POST",
      body: JSON.stringify({ source, folder_id: folderId || null }),
    });
  },

  move(paperId: string, folderId: string | null): Promise<Paper> {
    return apiClient.request<Paper>(`/papers/${paperId}/move`, {
      method: "PATCH",
      body: JSON.stringify({ folder_id: folderId }),
    });
  },

  updateMetadata(
    paperId: string,
    data: Partial<Pick<Paper, "title" | "authors" | "abstract" | "publication_year" | "doi" | "venue">>
  ): Promise<Paper> {
    return apiClient.request<Paper>(`/papers/${paperId}/metadata`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  remove(paperId: string): Promise<void> {
    return apiClient.request<void>(`/papers/${paperId}`, { method: "DELETE" });
  },

  getSections(paperId: string): Promise<PaperSectionItem[]> {
    return apiClient.request<PaperSectionItem[]>(`/papers/${paperId}/sections`);
  },

  getCitations(paperId: string): Promise<CitationItem[]> {
    return apiClient.request<CitationItem[]>(`/papers/${paperId}/citations`);
  },

  reextractCitations(paperId: string): Promise<CitationItem[]> {
    return apiClient.request<CitationItem[]>(`/papers/${paperId}/citations/reextract`, {
      method: "POST",
    });
  },
};

export const jobApi = {
  getActive(): Promise<AnalysisJob | null> {
    return apiClient.request<AnalysisJob | null>("/jobs/active");
  },

  getStatus(jobId: string): Promise<AnalysisJob> {
    return apiClient.request<AnalysisJob>(`/jobs/${jobId}`);
  },

  async streamEvents(
    jobId: string,
    onProgress: (ev: { status: string; current_step: string; progress_percentage: number; error_message?: string }) => void,
    signal?: AbortSignal
  ): Promise<void> {
    const res = await apiClient.openStream(`/jobs/${jobId}/events`, signal);
    const reader = res.body!.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    try {
      while (true) {
        if (signal?.aborted) break;
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n");
        buffer = blocks.pop() || "";
        for (const blk of blocks) {
          const line = blk.split("\n").find((l) => l.startsWith("data: "));
          if (!line) continue;
          try {
            const parsed = JSON.parse(line.slice(6));
            onProgress(parsed);
            if (parsed.status === "COMPLETED" || parsed.status === "FAILED") {
              return;
            }
          } catch {
            // ignore malformed SSE chunk
          }
        }
      }
    } finally {
      await reader.cancel().catch(() => undefined);
    }
  },
};

export const resultsApi = {
  get(paperId: string): Promise<FullAnalysisResult> {
    return apiClient.request<FullAnalysisResult>(`/results/${paperId}`);
  },

  async regenerate(
    paperId: string,
    onProgress?: (ev: { status: string; current_step: string; progress_percentage: number; error_message?: string }) => void
  ): Promise<FullAnalysisResult> {
    const res = await apiClient.request<RegenerationResponse>(`/results/${paperId}/regenerate`, {
      method: "POST",
    });
    if (res.status === "CACHED" && res.result) {
      return res.result;
    }
    if (res.job_id) {
      try {
        await jobApi.streamEvents(res.job_id, (ev) => {
          onProgress?.(ev);
          if (ev.status === "FAILED") {
            throw new Error(ev.error_message || "Profile regeneration failed.");
          }
        });
      } catch {
        for (let i = 0; i < 60; i++) {
          await new Promise((r) => setTimeout(r, 1500));
          const latest = await jobApi.getStatus(res.job_id).catch(() => null);
          if (!latest) break;
          onProgress?.({
            status: latest.status,
            current_step: latest.current_step,
            progress_percentage: latest.progress_percentage,
            error_message: latest.error_message || undefined,
          });
          if (latest.status === "COMPLETED") break;
          if (latest.status === "FAILED") {
            throw new Error(latest.error_message || "Profile regeneration failed.");
          }
        }
      }
    }
    return this.get(paperId);
  },

  fetchFigureBlob(paperId: string, figureId: string, signal?: AbortSignal): Promise<Blob> {
    return apiClient.fetchBlob(`/results/${paperId}/figures/${encodeURIComponent(figureId)}/image`, signal);
  },

  exportDocument(paperId: string, format: "md" | "pdf"): Promise<{ blob: Blob; filename: string }> {
    return apiClient.downloadBlob(`/results/${paperId}/export?format=${format}`);
  },
};

export const projectApi = {
  list(includeArchived = false): Promise<ResearchProject[]> {
    return apiClient.request<ResearchProject[]>(`/projects/?include_archived=${includeArchived}`);
  },

  create(data: { title: string; description?: string; research_question?: string }): Promise<ResearchProject> {
    return apiClient.request<ResearchProject>("/projects/", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  update(
    projectId: string,
    data: Partial<{ title: string; description: string; research_question: string; is_archived: boolean }>
  ): Promise<ResearchProject> {
    return apiClient.request<ResearchProject>(`/projects/${projectId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  remove(projectId: string): Promise<void> {
    return apiClient.request<void>(`/projects/${projectId}`, { method: "DELETE" });
  },

  listCollections(projectId: string): Promise<ProjectCollection[]> {
    return apiClient.request<ProjectCollection[]>(`/projects/${projectId}/collections`);
  },

  createCollection(
    projectId: string,
    data: { name: string; parent_collection_id?: string | null }
  ): Promise<ProjectCollection> {
    return apiClient.request<ProjectCollection>(`/projects/${projectId}/collections`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  deleteCollection(projectId: string, collectionId: string): Promise<void> {
    return apiClient.request<void>(`/projects/${projectId}/collections/${collectionId}`, {
      method: "DELETE",
    });
  },

  listPapers(
    projectId: string,
    filters?: { collection_id?: string; tag_id?: string; reading_status?: string; priority?: string }
  ): Promise<ProjectPaper[]> {
    const params = new URLSearchParams();
    if (filters?.collection_id) params.set("collection_id", filters.collection_id);
    if (filters?.tag_id) params.set("tag_id", filters.tag_id);
    if (filters?.reading_status) params.set("reading_status", filters.reading_status);
    if (filters?.priority) params.set("priority", filters.priority);
    const qs = params.toString() ? `?${params.toString()}` : "";
    return apiClient.request<ProjectPaper[]>(`/projects/${projectId}/papers${qs}`);
  },

  linkPaper(
    projectId: string,
    data: {
      paper_id: string;
      collection_id?: string | null;
      reading_status?: ReadingStatus;
      priority?: PriorityLevel;
      tag_ids?: string[];
    }
  ): Promise<ProjectPaper> {
    return apiClient.request<ProjectPaper>(`/projects/${projectId}/papers`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  updatePaper(
    projectId: string,
    paperId: string,
    data: {
      collection_id?: string | null;
      clear_collection?: boolean;
      reading_status?: ReadingStatus;
      priority?: PriorityLevel;
      tag_ids?: string[];
    }
  ): Promise<ProjectPaper> {
    return apiClient.request<ProjectPaper>(`/projects/${projectId}/papers/${paperId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  unlinkPaper(projectId: string, paperId: string): Promise<void> {
    return apiClient.request<void>(`/projects/${projectId}/papers/${paperId}`, {
      method: "DELETE",
    });
  },

  exportCitations(projectId: string, format: "bibtex" | "ris"): Promise<{ blob: Blob; filename: string }> {
    return apiClient.downloadBlob(`/projects/${projectId}/export?format=${format}`);
  },
};

export const tagApi = {
  list(): Promise<Tag[]> {
    return apiClient.request<Tag[]>("/tags/");
  },

  create(name: string, color: string): Promise<Tag> {
    return apiClient.request<Tag>("/tags/", {
      method: "POST",
      body: JSON.stringify({ name, color }),
    });
  },

  remove(tagId: string): Promise<void> {
    return apiClient.request<void>(`/tags/${tagId}`, { method: "DELETE" });
  },
};

export const noteApi = {
  listTemplates(): Promise<NoteTemplate[]> {
    return apiClient.request<NoteTemplate[]>("/note-templates");
  },

  createTemplate(data: {
    name: string;
    description?: string;
    fields_schema: TemplateField[];
  }): Promise<NoteTemplate> {
    return apiClient.request<NoteTemplate>("/note-templates", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  updateTemplate(
    templateId: string,
    data: Partial<{ name: string; description: string; fields_schema: TemplateField[] }>
  ): Promise<NoteTemplate> {
    return apiClient.request<NoteTemplate>(`/note-templates/${templateId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  deleteTemplate(templateId: string): Promise<void> {
    return apiClient.request<void>(`/note-templates/${templateId}`, { method: "DELETE" });
  },

  listPaperNotes(paperId: string, projectId?: string, sectionId?: string): Promise<PaperNote[]> {
    const params = new URLSearchParams();
    if (projectId) params.set("project_id", projectId);
    if (sectionId) params.set("section_id", sectionId);
    const qs = params.toString() ? `?${params.toString()}` : "";
    return apiClient.request<PaperNote[]>(`/papers/${paperId}/notes${qs}`);
  },

  createNote(
    paperId: string,
    data: {
      template_id?: string | null;
      section_id?: string | null;
      project_id?: string | null;
      title?: string;
      content_json: Record<string, unknown>;
    }
  ): Promise<PaperNote> {
    return apiClient.request<PaperNote>(`/papers/${paperId}/notes`, {
      method: "POST",
      body: JSON.stringify(data),
    });
  },

  updateNote(
    noteId: string,
    data: {
      title?: string;
      section_id?: string | null;
      project_id?: string | null;
      content_json?: Record<string, unknown>;
      expected_revision: number;
    }
  ): Promise<PaperNote> {
    return apiClient.request<PaperNote>(`/notes/${noteId}`, {
      method: "PATCH",
      body: JSON.stringify(data),
    });
  },

  deleteNote(noteId: string): Promise<void> {
    return apiClient.request<void>(`/notes/${noteId}`, { method: "DELETE" });
  },

  searchNotes(q: string): Promise<PaperNote[]> {
    return apiClient.request<PaperNote[]>(`/notes/search?q=${encodeURIComponent(q)}`);
  },

  exportNote(noteId: string, format: "md" | "pdf"): Promise<{ blob: Blob; filename: string }> {
    return apiClient.downloadBlob(`/notes/${noteId}/export?format=${format}`);
  },
};

export const usageApi = {
  getSummary(window: UsageWindow = "24h", paperId?: string | null): Promise<UsageSummary> {
    const params = new URLSearchParams({ window });
    if (paperId) params.set("paper_id", paperId);
    return apiClient.request<UsageSummary>(`/usage/summary?${params.toString()}`);
  },
};

export const apiKeyApi = {
  getSettings(): Promise<UserApiKeysSummary> {
    return apiClient.request<UserApiKeysSummary>("/settings/api-keys/");
  },

  saveKey(payload: UserApiKeyUpsertPayload): Promise<UserApiKeyItem> {
    return apiClient.request<UserApiKeyItem>("/settings/api-keys/", {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  activateProvider(provider: LLMProviderType): Promise<UserApiKeyItem> {
    return apiClient.request<UserApiKeyItem>(`/settings/api-keys/${provider}/activate`, {
      method: "POST",
    });
  },

  useSystemDefault(): Promise<UserApiKeysSummary> {
    return apiClient.request<UserApiKeysSummary>("/settings/api-keys/use-system", {
      method: "POST",
    });
  },

  deleteKey(provider: LLMProviderType): Promise<void> {
    return apiClient.request<void>(`/settings/api-keys/${provider}`, {
      method: "DELETE",
    });
  },

  testKey(payload: UserApiKeyTestPayload): Promise<UserApiKeyTestResponse> {
    return apiClient.request<UserApiKeyTestResponse>("/settings/api-keys/test", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
};

export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
