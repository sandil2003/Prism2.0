import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { SWRConfig } from "swr";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import Navbar from "@/components/layout/Navbar";
import Sidebar from "@/components/layout/Sidebar";
import MathIntuitionView from "@/components/papers/MathIntuitionView";
import MathMarkdown from "@/components/ui/MathMarkdown";
import NotesDrawer from "@/components/notes/NotesDrawer";
import UploadPaperModal from "@/components/ui/UploadPaperModal";
import SafeDeleteFolderModal from "@/components/bank/SafeDeleteFolderModal";
import LinkPaperModal from "@/components/projects/LinkPaperModal";
import ApiKeysSettingsPanel from "@/components/settings/ApiKeysSettingsPanel";
import SettingsPage from "@/app/(main)/settings/page";
import CitationMapView from "@/components/papers/CitationMapView";
import PaperBankPage from "@/app/(main)/bank/page";
import ResearchProjectsPage from "@/app/(main)/projects/page";
import ComprehensionReaderView from "@/components/papers/ComprehensionReaderView";
import OnboardingPage from "@/app/onboarding/page";
import LoginPage from "@/app/login/page";
import InteractiveLogoStory from "@/components/landing/InteractiveLogoStory";
import type { Paper, UserApiKeysSummary } from "@/lib/api/types";

let mockPathname = "/dashboard";
const mockPush = vi.fn();
const mockReplace = vi.fn();

const mockLogout = vi.fn().mockResolvedValue(undefined);
const mockLogin = vi.fn();
const mockSignup = vi.fn();
const mockCompleteOnboarding = vi.fn();
const mockUpdateBackground = vi.fn();

let mockAuthState = {
  user: { id: "u1", name: "Ada Lovelace", email: "ada@prism.test", onboarding_completed: true },
  profile: {
    user_id: "u1",
    academic_level: "PhD",
    domain_familiarity: "Expert",
    math_comfort_level: "Formal",
    preferred_explanation_style: "Balanced",
    affiliation: "Analytical Engine Lab",
    primary_field: "Computing",
    profile_hash: "hash-1",
    onboarding_completed: true,
    updated_at: "2026-12-12T00:00:00Z",
  },
  isAuthenticated: true,
  isAuthLoading: false,
  logout: mockLogout,
  login: mockLogin,
  signup: mockSignup,
  completeOnboarding: mockCompleteOnboarding,
  updateBackground: mockUpdateBackground,
};

const samplePaper: Paper = {
  id: "p1",
  title: "Attention Is All You Need",
  authors: ["Ashish Vaswani"],
  abstract: "Transformers abstract",
  file_size_bytes: 1024,
  page_count: 15,
  publication_year: 2017,
  venue: "NeurIPS",
  folder_id: "y1",
  created_at: "2026-12-12T00:00:00Z",
};

const samplePaper2: Paper = {
  ...samplePaper,
  id: "p2",
  title: "Denoising Diffusion Probabilistic Models",
  publication_year: 2020,
};

const mockSelectPaper = vi.fn();
const mockMovePaper = vi.fn();
const mockDeletePaper = vi.fn();
const mockUploadPaper = vi.fn();
const mockImportPaper = vi.fn();

let mockPaperContext = {
  papers: [samplePaper, samplePaper2],
  selectedPaperId: "p1" as string | null,
  selectedPaper: samplePaper as Paper | null,
  isLoading: false,
  isUploading: false,
  selectPaper: mockSelectPaper,
  clearSelectedPaper: vi.fn(),
  refreshPapers: vi.fn().mockResolvedValue([samplePaper, samplePaper2]),
  uploadPaper: mockUploadPaper,
  importPaper: mockImportPaper,
  movePaper: mockMovePaper,
  deletePaper: mockDeletePaper,
};

const mockClearActiveJob = vi.fn();
let mockActiveJob: {
  jobId: string;
  paperId: string;
  status: string;
  currentStep: string;
  progress: number;
  error?: string | null;
} | null = null;

const mockGetFolderTree = vi.fn();
const mockGetFolderPapers = vi.fn();
const mockGetUnfiledPapers = vi.fn();
const mockDeleteFolder = vi.fn();
const mockGetPaperById = vi.fn();
const mockGetSections = vi.fn();
const mockGetCitations = vi.fn();
const mockResultsGet = vi.fn();
const mockResultsRegenerate = vi.fn();
const mockResultsExport = vi.fn();
const mockProjectList = vi.fn();
const mockProjectListCollections = vi.fn();
const mockProjectListPapers = vi.fn();
const mockProjectRemove = vi.fn();
const mockTagList = vi.fn();
const mockListTemplates = vi.fn();
const mockListPaperNotes = vi.fn();
const mockCreateNote = vi.fn();
const mockUpdateNote = vi.fn();
const mockDeleteNote = vi.fn();
const mockExportNote = vi.fn();
const mockGetApiKeySettings = vi.fn();

vi.mock("next/navigation", () => ({
  usePathname: () => mockPathname,
  useRouter: () => ({ push: mockPush, replace: mockReplace }),
}));

vi.mock("next/image", () => ({
  default: ({
    priority: _priority,
    alt = "",
    ...props
  }: {
    src: string;
    alt?: string;
    width?: number;
    height?: number;
    className?: string;
    priority?: boolean;
  }) => {
    void _priority;
    return <img {...props} alt={alt} />;
  },
}));

vi.mock("@/lib/context/AuthContext", () => ({
  useAuth: () => mockAuthState,
}));

vi.mock("@/lib/context/PaperContext", () => ({
  usePaperContext: () => mockPaperContext,
  useOptionalPaperContext: () => mockPaperContext,
}));

vi.mock("@/lib/context/JobProgressContext", () => ({
  useJobProgress: () => ({ activeJob: mockActiveJob }),
  useJobProgressActions: () => ({ trackJobProgress: vi.fn(), clearActiveJob: mockClearActiveJob }),
}));

vi.mock("@/lib/api/services", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api/services")>();
  return {
    ...actual,
    bankApi: {
      getFolderTree: (...args: unknown[]) => mockGetFolderTree(...args),
      createFolder: vi.fn(),
      renameFolder: vi.fn(),
      deleteFolder: (...args: unknown[]) => mockDeleteFolder(...args),
      getFolderPapers: (...args: unknown[]) => mockGetFolderPapers(...args),
      getUnfiledPapers: (...args: unknown[]) => mockGetUnfiledPapers(...args),
    },
    paperApi: {
      list: () => Promise.resolve([samplePaper, samplePaper2]),
      getById: (...args: unknown[]) => mockGetPaperById(...args),
      upload: vi.fn(),
      importBySource: vi.fn(),
      move: vi.fn(),
      updateMetadata: vi.fn(),
      remove: vi.fn(),
      getSections: (...args: unknown[]) => mockGetSections(...args),
      getCitations: (...args: unknown[]) => mockGetCitations(...args),
    },
    resultsApi: {
      get: (...args: unknown[]) => mockResultsGet(...args),
      regenerate: (...args: unknown[]) => mockResultsRegenerate(...args),
      fetchFigureBlob: vi.fn(),
      exportDocument: (...args: unknown[]) => mockResultsExport(...args),
    },
    projectApi: {
      list: (...args: unknown[]) => mockProjectList(...args),
      create: vi.fn(),
      update: vi.fn(),
      remove: (...args: unknown[]) => mockProjectRemove(...args),
      listCollections: (...args: unknown[]) => mockProjectListCollections(...args),
      createCollection: vi.fn(),
      deleteCollection: vi.fn(),
      listPapers: (...args: unknown[]) => mockProjectListPapers(...args),
      linkPaper: vi.fn(),
      updatePaper: vi.fn(),
      unlinkPaper: vi.fn(),
      exportCitations: vi.fn(),
    },
    tagApi: {
      list: (...args: unknown[]) => mockTagList(...args),
      create: vi.fn(),
      remove: vi.fn(),
    },
    noteApi: {
      listTemplates: (...args: unknown[]) => mockListTemplates(...args),
      createTemplate: vi.fn(),
      updateTemplate: vi.fn(),
      deleteTemplate: vi.fn(),
      listPaperNotes: (...args: unknown[]) => mockListPaperNotes(...args),
      createNote: (...args: unknown[]) => mockCreateNote(...args),
      updateNote: (...args: unknown[]) => mockUpdateNote(...args),
      deleteNote: (...args: unknown[]) => mockDeleteNote(...args),
      searchNotes: vi.fn(),
      exportNote: (...args: unknown[]) => mockExportNote(...args),
    },
    apiKeyApi: {
      getSettings: (...args: unknown[]) => mockGetApiKeySettings(...args),
      saveKey: vi.fn(),
      activateProvider: vi.fn(),
      useSystemDefault: vi.fn(),
      deleteKey: vi.fn(),
      testKey: vi.fn(),
    },
    triggerBlobDownload: vi.fn(),
  };
});

function renderWithSWR(ui: React.ReactElement) {
  return render(
    <SWRConfig value={{ provider: () => new Map(), dedupingInterval: 0 }}>
      {ui}
    </SWRConfig>
  );
}

describe("Agent UI Fixes Regression (#30-#40)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockPathname = "/dashboard";
    mockActiveJob = null;
    mockAuthState = {
      ...mockAuthState,
      isAuthenticated: true,
      isAuthLoading: false,
    };
    mockPaperContext = {
      ...mockPaperContext,
      papers: [samplePaper, samplePaper2],
      selectedPaperId: "p1",
      selectedPaper: samplePaper,
    };
    mockGetFolderTree.mockResolvedValue({
      topics: [
        {
          id: "t1",
          name: "Transformers",
          folder_type: "TOPIC",
          paper_count: 1,
          created_at: "2026-12-12T00:00:00Z",
          years: [
            {
              id: "y1",
              user_id: "u1",
              parent_id: "t1",
              folder_type: "YEAR",
              name: "2017",
              paper_count: 1,
              created_at: "2026-12-12T00:00:00Z",
            },
          ],
        },
      ],
      unfiled_count: 0,
    });
    mockGetFolderPapers.mockResolvedValue([samplePaper]);
    mockGetUnfiledPapers.mockResolvedValue([]);
    mockGetPaperById.mockImplementation(async (id: string) =>
      id === "p2" ? samplePaper2 : samplePaper
    );
    mockGetSections.mockResolvedValue([]);
    mockGetCitations.mockResolvedValue([]);
    mockProjectList.mockResolvedValue([]);
    mockProjectListCollections.mockResolvedValue([]);
    mockProjectListPapers.mockResolvedValue([]);
    mockTagList.mockResolvedValue([]);
    mockListTemplates.mockResolvedValue([
      {
        id: "tpl-1",
        user_id: null,
        name: "Default",
        is_system_preset: true,
        is_default: true,
        version: 1,
        fields_schema: [
          {
            field_id: "bullets",
            label: "Bullets",
            helper_prompt: "Key points",
            field_type: "bullet_list",
            required: false,
          },
        ],
        created_at: "2026-12-12T00:00:00Z",
      },
    ]);
    mockListPaperNotes.mockResolvedValue([]);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("#30/#39: renders mobile navigation toggle, opens/closes mobile Sidebar drawer, and shows dismissible FAILED job state", () => {
    const onToggleMobileNav = vi.fn();
    mockActiveJob = {
      jobId: "j1",
      paperId: "p1",
      status: "FAILED",
      currentStep: "Extraction",
      progress: 40,
      error: "Provider API key quota exceeded",
    };

    const { rerender } = render(
      <>
        <Navbar
          onToggleMobileNav={onToggleMobileNav}
          isMobileNavOpen={false}
          onToggleUsagePanel={vi.fn()}
        />
        <Sidebar isMobileOpen={false} onCloseMobile={onToggleMobileNav} />
      </>
    );

    const mobileBtn = screen.getByTestId("navbar-mobile-menu-button");
    expect(mobileBtn).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(mobileBtn);
    expect(onToggleMobileNav).toHaveBeenCalledTimes(1);

    const onCloseMobile = vi.fn();
    rerender(
      <>
        <Navbar
          onToggleMobileNav={onToggleMobileNav}
          isMobileNavOpen={true}
          onToggleUsagePanel={vi.fn()}
        />
        <Sidebar isMobileOpen={true} onCloseMobile={onCloseMobile} />
      </>
    );

    const drawer = screen.getByTestId("mobile-sidebar-drawer");
    expect(drawer).toHaveAttribute("role", "dialog");
    expect(screen.getAllByText("Provider API key quota exceeded").length).toBeGreaterThanOrEqual(1);

    fireEvent.click(screen.getAllByTestId("active-job-dismiss-btn")[0]);
    expect(mockClearActiveJob).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByTestId("mobile-sidebar-backdrop"));
    expect(onCloseMobile).toHaveBeenCalledTimes(1);

    fireEvent.keyDown(window, { key: "Escape" });
    expect(onCloseMobile).toHaveBeenCalledTimes(2);
  });

  it("#31: closes Navbar user profile dropdown on outside mousedown, Escape, and Usage click", () => {
    const onToggleUsagePanel = vi.fn();
    render(
      <div>
        <div data-testid="outside-area">Outside</div>
        <Navbar onToggleUsagePanel={onToggleUsagePanel} isUsagePanelOpen={false} />
      </div>
    );

    const menuBtn = screen.getByTestId("navbar-user-menu");
    expect(menuBtn).toHaveAttribute("aria-expanded", "false");
    expect(menuBtn).toHaveAttribute("aria-haspopup", "menu");

    fireEvent.click(menuBtn);
    expect(menuBtn).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("menu")).toBeInTheDocument();

    fireEvent.mouseDown(screen.getByTestId("outside-area"));
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();

    fireEvent.click(menuBtn);
    expect(screen.getByRole("menu")).toBeInTheDocument();
    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();

    fireEvent.click(menuBtn);
    expect(screen.getByRole("menu")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("navbar-usage-button"));
    expect(onToggleUsagePanel).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("#32: keeps Softmax Scaling Factor marker on Gaussian curve, supports heatmap click, and resets equation index per paper", async () => {
    const twoEquationsResult = {
      paper_id: "p1",
      title: "Paper 1",
      section_count: 1,
      profile_mismatch: false,
      thinking_mode: "off",
      figures: [],
      section_overview: { paper_title: "Paper 1", high_level_summary: "", sections: [] },
      math_visuals: {
        overall_mathematical_intuition: "Overview",
        visualizations: [],
        equations: [
          {
            equation_id: "e1",
            equation_number: "Eq. 1",
            latex: "x=1",
            meaning: "First equation",
            variables: [],
            what_it_calculates: "A",
            why_used: "B",
            mathematical_intuition: "C",
            parameter_effects: "D",
            methodology_connection: "E",
          },
          {
            equation_id: "e2",
            equation_number: "Eq. 2",
            latex: "y=2",
            meaning: "Second equation",
            variables: [],
            what_it_calculates: "A2",
            why_used: "B2",
            mathematical_intuition: "C2",
            parameter_effects: "D2",
            methodology_connection: "E2",
          },
        ],
      },
      related_research: {
        related_works: [],
        author_stated_gaps: [],
        prism_inferred_gaps: [],
        future_directions: [],
      },
      validation_status: { passed: true, confidence: 1, issues: [] },
      created_at: "2026-12-12T00:00:00Z",
    };

    mockResultsGet.mockResolvedValue(twoEquationsResult);

    const { rerender } = renderWithSWR(<MathIntuitionView paperId="p1" />);
    await waitFor(() => expect(screen.getByText("Eq. 2")).toBeInTheDocument());

    const expectedY = (x: number) => Number((120 - 95 * Math.exp(-Math.pow((x - 140) / 48, 2))).toFixed(2));

    const marker = screen.getByTestId("softmax-curve-marker");
    expect(Number(marker.getAttribute("cx"))).toBe(140);
    expect(Number(marker.getAttribute("cy"))).toBe(25);

    const slider = screen.getByLabelText("Scaling (√d_k):");
    fireEvent.change(slider, { target: { value: "1" } });
    expect(Number(marker.getAttribute("cx"))).toBe(238);
    expect(Number(marker.getAttribute("cy"))).toBe(expectedY(238));

    fireEvent.change(slider, { target: { value: "16" } });
    expect(Number(marker.getAttribute("cx"))).toBe(28);
    expect(Number(marker.getAttribute("cy"))).toBe(expectedY(28));

    const cell = screen.getByRole("button", { name: "Attention from it to animal: 64%" });
    fireEvent.click(cell);
    expect(screen.getByText("64.0%")).toBeInTheDocument();

    fireEvent.click(screen.getByText("Eq. 2"));
    expect(screen.getByText("Second equation")).toBeInTheDocument();

    rerender(
      <SWRConfig value={{ provider: () => new Map(), dedupingInterval: 0 }}>
        <MathIntuitionView paperId="p2" />
      </SWRConfig>
    );
    await waitFor(() => expect(screen.getByText("First equation")).toBeInTheDocument());
  });

  it("#33: renders _italic_, *italic*, ### headings, ordered lists, and bullet_list preview without corrupting snake_case or KaTeX", async () => {
    const { container, unmount } = render(
      <MathMarkdown
        content={
          "### Subheading\n\n_Empty_ and *stressed* stay separate from snake_case_identifier and $d_k$.\n\n1. First item\n2. Second item"
        }
      />
    );

    expect(screen.getByText("Subheading")).toBeInTheDocument();
    expect(container.querySelector("em")?.textContent).toBe("Empty");
    expect(container.querySelectorAll("em")).toHaveLength(2);
    expect(container.textContent).toContain("snake_case_identifier");
    expect(container.querySelectorAll("ol li")).toHaveLength(2);
    expect(container.querySelectorAll(".katex")).toHaveLength(1);
    unmount();

    mockListPaperNotes.mockResolvedValue([
      {
        id: "n1",
        user_id: "u1",
        paper_id: "p1",
        template_id: "tpl-1",
        section_id: null,
        project_id: null,
        title: "Bullet Note",
        template_version: 1,
        template_snapshot: [
          {
            field_id: "bullets",
            label: "Bullets",
            helper_prompt: "Key points",
            field_type: "bullet_list",
            required: false,
          },
          {
            field_id: "empty_sec",
            label: "Empty Section",
            helper_prompt: "",
            field_type: "markdown",
            required: false,
          },
        ],
        content_json: { bullets: ["Alpha point", "Beta point"] },
        rendered_markdown: "",
        revision: 1,
        created_at: "2026-12-12T00:00:00Z",
        updated_at: "2026-12-12T00:00:00Z",
      },
    ]);

    render(<NotesDrawer paperId="p1" isOpen={true} onClose={vi.fn()} />);
    await waitFor(() => expect(screen.getByTestId("note-save-state")).toHaveTextContent("Saved v1"));

    fireEvent.click(screen.getByTestId("note-preview-toggle"));
    expect(screen.getByText("Alpha point").closest("li")).not.toBeNull();
    expect(screen.getByText("Beta point").closest("li")).not.toBeNull();
    expect(screen.getByText("Empty").tagName.toLowerCase()).toBe("em");
    expect(screen.queryByText("_Empty_")).not.toBeInTheDocument();
  });

  it("#34: equips modals and NotesDrawer with dialog semantics, Escape/backdrop dismissal, error state, and delete confirmation", async () => {
    const onCloseUpload = vi.fn();
    const { unmount: unmountUpload } = render(
      <UploadPaperModal isOpen={true} onClose={onCloseUpload} />
    );
    await waitFor(() => expect(screen.getByRole("dialog")).toBeInTheDocument());
    fireEvent.keyDown(window, { key: "Escape" });
    fireEvent.click(screen.getByTestId("upload-modal"));
    expect(onCloseUpload).toHaveBeenCalledTimes(2);
    unmountUpload();

    const onCancelDeleteFolder = vi.fn();
    const { unmount: unmountSafeDelete } = render(
      <SafeDeleteFolderModal
        folderName="Vision"
        impact={{
          folder_id: "t1",
          deleted: false,
          papers_affected: 1,
          project_links_affected: 0,
          notes_affected: 0,
          message: "Not empty",
        }}
        busy={false}
        onCancel={onCancelDeleteFolder}
        onConfirm={vi.fn()}
      />
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.keyDown(window, { key: "Escape" });
    fireEvent.click(screen.getByTestId("safe-delete-modal"));
    expect(onCancelDeleteFolder).toHaveBeenCalledTimes(2);
    unmountSafeDelete();

    const onCloseLink = vi.fn();
    const { unmount: unmountLink } = render(
      <LinkPaperModal
        isOpen={true}
        onClose={onCloseLink}
        bankPapers={[samplePaper]}
        linkedPaperIds={new Set()}
        collections={[]}
        onLink={vi.fn()}
      />
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.keyDown(window, { key: "Escape" });
    fireEvent.click(screen.getByTestId("link-paper-modal"));
    expect(onCloseLink).toHaveBeenCalledTimes(2);
    unmountLink();

    mockListPaperNotes.mockResolvedValue([
      {
        id: "n2",
        user_id: "u1",
        paper_id: "p1",
        template_id: "tpl-1",
        section_id: null,
        project_id: null,
        title: "Test Note",
        template_version: 1,
        template_snapshot: [
          {
            field_id: "notes",
            label: "Notes",
            helper_prompt: "",
            field_type: "markdown",
            required: false,
          },
        ],
        content_json: { notes: "Initial" },
        rendered_markdown: "",
        revision: 1,
        created_at: "2026-12-12T00:00:00Z",
        updated_at: "2026-12-12T00:00:00Z",
      },
    ]);
    mockUpdateNote.mockRejectedValueOnce(new Error("Server unavailable"));

    const onCloseNotes = vi.fn();
    render(<NotesDrawer paperId="p1" isOpen={true} onClose={onCloseNotes} />);
    await waitFor(() => expect(screen.getByTestId("note-save-state")).toHaveTextContent("Saved v1"));
    expect(screen.getByRole("dialog")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("note-delete-btn"));
    expect(mockDeleteNote).not.toHaveBeenCalled();
    expect(screen.getByTestId("note-confirm-delete-btn")).toBeInTheDocument();

    vi.useFakeTimers();
    fireEvent.change(screen.getByPlaceholderText("Write Markdown or $LaTeX$ math..."), {
      target: { value: "Edited content" },
    });
    expect(screen.getByTestId("note-save-state")).toHaveTextContent("Saving...");
    await act(async () => {
      await vi.advanceTimersByTimeAsync(1300);
    });
    expect(screen.getByTestId("note-save-state")).toHaveTextContent("Save failed");
    vi.useRealTimers();

    fireEvent.click(screen.getByTestId("notes-backdrop"));
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onCloseNotes).toHaveBeenCalledTimes(2);
  });

  it("#35: hydrates active BYOK provider, custom model ID, and fast-tier model on initial load", async () => {
    const summary: UserApiKeysSummary = {
      active_mode: "byok",
      active_provider: "openai",
      active_model: "gpt-4.5-preview",
      system_default_provider: "mock",
      system_default_model: "gpt-4o-mini",
      keys: [
        {
          id: "k-openai",
          provider: "openai",
          key_hint: "sk-p••••1234",
          model_name: "gpt-4.5-preview",
          fast_model_name: "gpt-4o-mini",
          is_active: true,
          validation_status: "valid",
          last_validated_at: "2026-12-12T00:00:00Z",
          created_at: "2026-12-12T00:00:00Z",
          updated_at: "2026-12-12T00:00:00Z",
        },
      ],
      supported_providers: [
        {
          provider: "gemini",
          display_name: "Google Gemini",
          default_model: "gemini-2.5-flash",
          default_fast_model: "gemini-2.5-flash",
          recommended_models: ["gemini-2.5-flash"],
        },
        {
          provider: "openai",
          display_name: "OpenAI",
          default_model: "gpt-4o-mini",
          default_fast_model: "gpt-4o-mini",
          recommended_models: ["gpt-4o-mini", "gpt-4o"],
        },
        {
          provider: "anthropic",
          display_name: "Anthropic",
          default_model: "claude-sonnet-4-20250514",
          default_fast_model: "claude-3-5-haiku-latest",
          recommended_models: ["claude-sonnet-4-20250514"],
        },
      ],
    };
    mockGetApiKeySettings.mockResolvedValue(summary);

    renderWithSWR(<ApiKeysSettingsPanel />);

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "OpenAI Configuration" })).toBeInTheDocument()
    );
    expect(screen.getByTestId("custom-model-input")).toHaveValue("gpt-4.5-preview");
    expect(screen.getByTestId("fast-model-input")).toHaveValue("gpt-4o-mini");
  });

  it("#36: allows removing added template fields in Settings while keeping at least one field", async () => {
    renderWithSWR(<SettingsPage />);
    await waitFor(() => expect(mockListTemplates).toHaveBeenCalled());

    fireEvent.click(screen.getByTestId("settings-tab-templates"));
    expect(screen.queryByTestId("remove-template-field-0")).not.toBeInTheDocument();

    fireEvent.click(screen.getByTestId("add-template-field-btn"));
    expect(screen.getByTestId("remove-template-field-0")).toBeInTheDocument();
    expect(screen.getByTestId("remove-template-field-1")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("remove-template-field-1"));
    expect(screen.queryByTestId("template-field-row-1")).not.toBeInTheDocument();
    expect(screen.queryByTestId("remove-template-field-0")).not.toBeInTheDocument();
  });

  it("#37: renders CitationMapView empty search feedback, keyboard-accessible nodes, and conditional ellipsis", async () => {
    mockGetCitations.mockResolvedValue([
      {
        id: "c1",
        paper_id: "p1",
        citation_key: "[1]",
        title: "ResNet",
        authors: ["Kaiming He"],
        year: 2016,
      },
      {
        id: "c2",
        paper_id: "p1",
        citation_key: "[2]",
        title: "Very Long Paper Title Exceeding Fourteen",
        authors: ["Author B"],
        year: 2017,
      },
    ]);

    renderWithSWR(<CitationMapView paperId="p1" />);
    await waitFor(() => expect(screen.getByText("ResNet")).toBeInTheDocument());

    fireEvent.change(screen.getByTestId("citation-search-input"), {
      target: { value: "nonexistent-xyz" },
    });
    expect(screen.getByTestId("citation-empty-search")).toHaveTextContent("No matching citations");
    expect(screen.getByText("0 of 2 references")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Clear search" }));
    expect(screen.getByText("ResNet")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Lineage Constellation/i }));
    expect(screen.getAllByText("ResNet").length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByText("ResNet...")).not.toBeInTheDocument();

    const secondNode = screen.getByRole("button", {
      name: "Inspect citation [2]: Very Long Paper Title Exceeding Fourteen",
    });
    fireEvent.keyDown(secondNode, { key: "Enter" });
    expect(
      screen.getByRole("heading", { name: "Very Long Paper Title Exceeding Fourteen" })
    ).toBeInTheDocument();
  });

  it("#38: requires confirmation before deleting papers in Paper Bank or projects in Research Projects", async () => {
    const { unmount: unmountBank } = render(<PaperBankPage />);
    await waitFor(() => expect(screen.getByTestId("bank-paper-row")).toBeInTheDocument());

    fireEvent.click(screen.getByLabelText("Delete Attention Is All You Need"));
    expect(mockDeletePaper).not.toHaveBeenCalled();
    expect(screen.getByTestId("confirm-delete-paper-btn")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("cancel-delete-paper-btn"));
    expect(screen.queryByTestId("confirm-delete-paper-btn")).not.toBeInTheDocument();
    unmountBank();

    mockProjectList.mockResolvedValue([
      {
        id: "proj-1",
        user_id: "u1",
        title: "Survey Project",
        is_archived: false,
        paper_count: 0,
        created_at: "2026-12-12T00:00:00Z",
        updated_at: "2026-12-12T00:00:00Z",
      },
    ]);

    render(<ResearchProjectsPage />);
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Survey Project" })).toBeInTheDocument()
    );

    fireEvent.click(screen.getByLabelText("Delete project Survey Project"));
    expect(mockProjectRemove).not.toHaveBeenCalled();
    expect(screen.getByTestId("confirm-delete-project-btn")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("cancel-delete-project-btn"));
    expect(screen.queryByTestId("confirm-delete-project-btn")).not.toBeInTheDocument();
  });

  it("#39: surfaces ComprehensionReaderView regeneration errors, Onboarding errors, and Login label bindings", async () => {
    mockResultsGet.mockResolvedValue(null);
    mockResultsRegenerate.mockRejectedValueOnce(new Error("Missing active API key"));

    const { unmount: unmountReader } = renderWithSWR(<ComprehensionReaderView paperId="p1" />);
    await waitFor(() =>
      expect(screen.getByText("Synthesize 4–5 Section Document")).toBeInTheDocument()
    );
    fireEvent.click(screen.getByText("Synthesize 4–5 Section Document"));
    await waitFor(() =>
      expect(screen.getByTestId("comprehension-error")).toHaveTextContent(
        "Missing active API key"
      )
    );
    unmountReader();

    mockCompleteOnboarding.mockRejectedValueOnce(new Error("Failed to save profile"));
    const { unmount: unmountOnboarding } = render(<OnboardingPage />);
    fireEvent.click(screen.getByTestId("onboarding-skip"));
    await waitFor(() =>
      expect(screen.getByTestId("onboarding-error")).toHaveTextContent("Failed to save profile")
    );
    unmountOnboarding();

    render(<LoginPage />);
    expect(screen.getByLabelText("Email Address")).toHaveAttribute("id", "login-email");
    expect(screen.getByLabelText("Password")).toHaveAttribute("id", "login-password");
  });

  it("#40: makes InteractiveLogoStory sticky container scrollable on mobile without clipping", () => {
    Object.defineProperty(window, "matchMedia", {
      writable: true,
      value: vi.fn().mockImplementation((query: string) => ({
        matches: false,
        media: query,
        onchange: null,
        addListener: vi.fn(),
        removeListener: vi.fn(),
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    });

    const { container } = render(<InteractiveLogoStory />);
    const stickyContainer = container.querySelector("#story > div");
    expect(stickyContainer).not.toBeNull();
    expect(stickyContainer).toHaveClass("overflow-y-auto", "lg:overflow-hidden");
    expect(stickyContainer).toHaveClass("min-h-[calc(100vh-76px)]", "lg:h-[calc(100vh-76px)]");
  });
});
