import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { SWRConfig } from "swr";
import { beforeEach, describe, expect, it, vi } from "vitest";
import Sidebar from "@/components/layout/Sidebar";
import PaperBankPage from "@/app/(main)/bank/page";
import DashboardOverview from "@/app/(main)/dashboard/page";
import ResearchProjectsPage from "@/app/(main)/projects/page";
import ComprehensionReaderView from "@/components/papers/ComprehensionReaderView";
import MathIntuitionView from "@/components/papers/MathIntuitionView";
import FutureWorkView from "@/components/papers/FutureWorkView";
import NotesDrawer from "@/components/notes/NotesDrawer";
import SettingsPage from "@/app/(main)/settings/page";
import UploadPaperModal from "@/components/ui/UploadPaperModal";
import PrismSelect from "@/components/ui/PrismSelect";
import type { Paper } from "@/lib/api/types";

let mockPathname = "/dashboard";
const mockPush = vi.fn();
const mockSelectPaper = vi.fn();
const mockMovePaper = vi.fn().mockResolvedValue(undefined);
const mockDeletePaper = vi.fn().mockResolvedValue(undefined);
const mockClearActiveJob = vi.fn();
const mockUpdateBackground = vi.fn();

const samplePaper: Paper = {
  id: "p1",
  title:
    "Multimodal Sentiment Analysis: A Survey of Methods, Trends, And Challenges Across Cross-Modal Benchmarks",
  authors: ["Ashish Vaswani", "Noam Shazeer"],
  abstract: "Survey abstract",
  file_size_bytes: 2048,
  page_count: 15,
  publication_year: 2026,
  venue: "CVPR",
  folder_id: "y2026",
  status: "DOCLING_PARSING",
  created_at: "2026-12-12T00:00:00Z",
};

let mockActiveJob: {
  jobId: string;
  paperId: string;
  status: string;
  currentStep: string;
  progress: number;
  error?: string | null;
} | null = null;

const mockAuthState = {
  user: { id: "u1", name: "Ada Lovelace", email: "ada@prism.test", onboarding_completed: true },
  profile: {
    user_id: "u1",
    academic_level: "Undergraduate",
    domain_familiarity: "Beginner",
    math_comfort_level: "Conceptual",
    preferred_explanation_style: "Intuitive",
    affiliation: "Analytical Lab",
    primary_field: "Computer Vision",
    profile_hash: "1458f199674d4734",
    onboarding_completed: true,
    updated_at: "2026-12-12T00:00:00Z",
  },
  isAuthenticated: true,
  isAuthLoading: false,
  logout: vi.fn(),
  login: vi.fn(),
  signup: vi.fn(),
  completeOnboarding: vi.fn(),
  updateBackground: mockUpdateBackground,
};

const mockGetFolderTree = vi.fn();
const mockGetFolderPapers = vi.fn();
const mockGetUnfiledPapers = vi.fn();
const mockGetPaperById = vi.fn();
const mockGetSections = vi.fn();
const mockResultsGet = vi.fn();
const mockProjectList = vi.fn();
const mockProjectListCollections = vi.fn();
const mockProjectListPapers = vi.fn();
const mockProjectUpdatePaper = vi.fn();
const mockTagList = vi.fn();
const mockListTemplates = vi.fn();
const mockListPaperNotes = vi.fn();

vi.mock("next/navigation", () => ({
  usePathname: () => mockPathname,
  useRouter: () => ({ push: mockPush, replace: vi.fn() }),
}));

vi.mock("@/lib/context/AuthContext", () => ({
  useAuth: () => mockAuthState,
}));

vi.mock("@/lib/context/PaperContext", () => ({
  usePaperContext: () => ({
    papers: [samplePaper],
    selectedPaperId: "p1",
    selectedPaper: samplePaper,
    isLoading: false,
    isUploading: false,
    selectPaper: mockSelectPaper,
    clearSelectedPaper: vi.fn(),
    refreshPapers: vi.fn().mockResolvedValue([samplePaper]),
    uploadPaper: vi.fn(),
    importPaper: vi.fn(),
    movePaper: mockMovePaper,
    deletePaper: mockDeletePaper,
  }),
  useOptionalPaperContext: () => null,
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
      deleteFolder: vi.fn(),
      getFolderPapers: (...args: unknown[]) => mockGetFolderPapers(...args),
      getUnfiledPapers: (...args: unknown[]) => mockGetUnfiledPapers(...args),
    },
    paperApi: {
      list: () => Promise.resolve([samplePaper]),
      getById: (...args: unknown[]) => mockGetPaperById(...args),
      upload: vi.fn(),
      importBySource: vi.fn(),
      move: vi.fn(),
      updateMetadata: vi.fn(),
      remove: vi.fn(),
      getSections: (...args: unknown[]) => mockGetSections(...args),
      getCitations: vi.fn().mockResolvedValue([]),
    },
    resultsApi: {
      get: (...args: unknown[]) => mockResultsGet(...args),
      regenerate: vi.fn(),
      fetchFigureBlob: vi.fn(),
      exportDocument: vi.fn(),
    },
    projectApi: {
      list: (...args: unknown[]) => mockProjectList(...args),
      create: vi.fn(),
      update: vi.fn(),
      remove: vi.fn(),
      listCollections: (...args: unknown[]) => mockProjectListCollections(...args),
      createCollection: vi.fn(),
      deleteCollection: vi.fn(),
      listPapers: (...args: unknown[]) => mockProjectListPapers(...args),
      linkPaper: vi.fn(),
      updatePaper: (...args: unknown[]) => mockProjectUpdatePaper(...args),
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
      createNote: vi.fn(),
      updateNote: vi.fn(),
      deleteNote: vi.fn(),
      searchNotes: vi.fn(),
      exportNote: vi.fn(),
    },
    apiKeyApi: {
      getSettings: vi.fn().mockResolvedValue({
        active_mode: "system",
        active_provider: null,
        active_model: null,
        system_default_provider: "mock",
        system_default_model: "gpt-4o-mini",
        keys: [],
        supported_providers: [],
      }),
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
    <SWRConfig value={{ provider: () => new Map(), dedupingInterval: 0 }}>{ui}</SWRConfig>
  );
}

describe("GitHub UI Fixes Regression (#11-#20, #22, #25-#28, #42)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockPathname = "/dashboard";
    mockActiveJob = null;

    mockGetFolderTree.mockResolvedValue({
      topics: [
        {
          id: "t1",
          name: "Computer vision",
          folder_type: "TOPIC",
          paper_count: 1,
          created_at: "2026-12-12T00:00:00Z",
          years: [
            {
              id: "y2025",
              user_id: "u1",
              parent_id: "t1",
              folder_type: "YEAR",
              name: "2025",
              paper_count: 0,
              created_at: "2026-12-12T00:00:00Z",
            },
            {
              id: "y2026",
              user_id: "u1",
              parent_id: "t1",
              folder_type: "YEAR",
              name: "2026",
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
    mockGetPaperById.mockResolvedValue(samplePaper);
    mockGetSections.mockResolvedValue([]);
    mockResultsGet.mockResolvedValue({
      paper_id: "p1",
      title: samplePaper.title,
      section_count: 5,
      profile_mismatch: false,
      thinking_mode: "medium",
      figures: [],
      section_overview: { paper_title: samplePaper.title, high_level_summary: "Overview", sections: [] },
      comprehension_document: {
        executive_takeaway: "Key takeaway",
        sections: [
          {
            order: 1,
            title: "Problem",
            summary: "Summary text",
            key_points: ["Point A"],
            source_pages: [1],
            figure_ids: [],
            terminology: [],
          },
        ],
      },
      math_visuals: {
        overall_mathematical_intuition: "Core intuition",
        visualizations: [],
        equations: [],
      },
      related_research: {
        related_works: [],
        author_stated_gaps: [],
        prism_inferred_gaps: [],
        future_directions: [],
      },
      validation_status: { passed: true, confidence: 1, issues: [] },
      created_at: "2026-12-12T00:00:00Z",
    });
    mockProjectList.mockResolvedValue([
      {
        id: "proj-1",
        user_id: "u1",
        title: "Vision Survey",
        is_archived: false,
        paper_count: 1,
        created_at: "2026-12-12T00:00:00Z",
        updated_at: "2026-12-12T00:00:00Z",
      },
    ]);
    mockProjectListCollections.mockResolvedValue([]);
    mockProjectListPapers.mockResolvedValue([
      {
        id: "pp-1",
        project_id: "proj-1",
        paper_id: "p1",
        paper_title: samplePaper.title,
        paper_authors: samplePaper.authors,
        publication_year: 2026,
        reading_status: "TO_READ",
        priority: "MEDIUM",
        tags: [],
        added_at: "2026-12-12T00:00:00Z",
      },
    ]);
    mockProjectUpdatePaper.mockResolvedValue({});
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
            field_id: "notes",
            label: "Notes",
            helper_prompt: "",
            field_type: "markdown",
            required: false,
          },
        ],
        created_at: "2026-12-12T00:00:00Z",
      },
    ]);
    mockListPaperNotes.mockResolvedValue([]);
    mockUpdateBackground.mockResolvedValue({ ...mockAuthState.profile, academic_level: "PhD" });
  });

  it("#11 & #42: removes colored dots from Sidebar and formats ActiveJobPill as Analysing... without Docling", () => {
    mockActiveJob = {
      jobId: "job-1",
      paperId: "p1",
      status: "DOCLING_PARSING",
      currentStep: "Docling parsing PDF layout, tables & figures...",
      progress: 15,
    };

    const { container, rerender } = render(<Sidebar />);

    // #11: No colored dot indicators on nav links or Active Paper card
    expect(container.querySelectorAll("nav a span.rounded-full")).toHaveLength(0);
    expect(container.querySelectorAll("span.w-2\\.5.h-2\\.5.rounded-full")).toHaveLength(0);

    // #42: No Docling / DOCLING_PARSING visible; shows Analysing..., 15%, and cleaned step text
    const jobCard = screen.getByTestId("active-job-pill");
    expect(within(jobCard).getByText("Analysing...")).toBeInTheDocument();
    expect(within(jobCard).getByText("15%")).toBeInTheDocument();
    expect(within(jobCard).getByText("parsing PDF layout, tables & figures...")).toBeInTheDocument();
    expect(within(jobCard).queryByText(/docling/i)).not.toBeInTheDocument();

    // Preserves FAILED dismiss action
    mockActiveJob = {
      jobId: "job-1",
      paperId: "p1",
      status: "FAILED",
      currentStep: "Extraction",
      progress: 40,
      error: "Provider quota exceeded",
    };
    rerender(<Sidebar />);
    expect(screen.getByText("Analysis failed")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("active-job-dismiss-btn"));
    expect(mockClearActiveJob).toHaveBeenCalledTimes(1);
  });

  it("#12, #13, #14, #15: cleans Paper Bank header, sorts year grid, removes Read 4-5 Doc, and uses PrismSelect", async () => {
    const { container } = render(<PaperBankPage />);
    await waitFor(() => expect(screen.getByTestId("bank-paper-row")).toBeInTheDocument());

    // #13: Removed Ruby Facet pill
    expect(screen.queryByText(/Ruby Facet/i)).not.toBeInTheDocument();

    // #14: Structured sorted year grid (2026 before 2025)
    const yearGrid = screen.getByTestId("bank-year-grid");
    const yearButtons = within(yearGrid).getAllByRole("button", { name: /^202/ });
    expect(yearButtons.map((b) => b.textContent)).toEqual(["20261", "20250"]);

    // #12: Read 4-5 Doc removed; truncation wrapper prevents title collision
    expect(screen.queryByText(/Read 4–5 Doc/i)).not.toBeInTheDocument();
    const row = screen.getByTestId("bank-paper-row");
    expect(row.querySelector("span.truncate")).not.toBeNull();

    // #15: Custom PrismSelect replaces native <select>
    expect(container.querySelectorAll("select")).toHaveLength(0);
    const moveCombo = within(row).getByRole("combobox", { name: "Move to folder" });
    fireEvent.click(moveCombo);
    fireEvent.click(screen.getByRole("option", { name: "Unfiled" }));
    await waitFor(() => expect(mockMovePaper).toHaveBeenCalledWith("p1", null));
  });

  it("#16, #26, #42: removes Dashboard profile badge, renames button to Summary, and sanitizes paper status", async () => {
    renderWithSWR(<DashboardOverview />);
    await waitFor(() => expect(mockGetFolderTree).toHaveBeenCalled());
    await waitFor(() => expect(mockProjectList).toHaveBeenCalled());

    expect(screen.queryByText(/Undergraduate · Conceptual Math/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Personalized Research Studio/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Open 4–5 Section Doc/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/DOCLING_PARSING/i)).not.toBeInTheDocument();

    expect(screen.getByRole("link", { name: "Summary" })).toHaveAttribute("href", "/papers/p1/summary");
    expect(screen.getByText("Analysing...")).toBeInTheDocument();
  });

  it("#17, #18, #15: cleans Research Projects header, centers tag + button, and uses PrismSelect", async () => {
    const { container } = render(<ResearchProjectsPage />);
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Vision Survey" })).toBeInTheDocument()
    );

    expect(screen.queryByText(/Cerulean Spectrum/i)).not.toBeInTheDocument();

    const addTagBtn = screen.getByRole("button", { name: "Add tag" });
    expect(addTagBtn).toHaveClass("inline-flex", "items-center", "justify-center");

    expect(container.querySelectorAll("select")).toHaveLength(0);
    const priorityCombo = await screen.findByRole("combobox", { name: new RegExp(`Priority for`) });
    fireEvent.click(priorityCombo);
    fireEvent.click(screen.getByRole("option", { name: "High" }));
    await waitFor(() =>
      expect(mockProjectUpdatePaper).toHaveBeenCalledWith("proj-1", "p1", { priority: "HIGH" })
    );
  });

  it("#19, #20, #22, #25, #27, #28: removes unwanted badges/subtitles across Reader, Notes, Math, Future Work, and Settings", async () => {
    // #19 ComprehensionReaderView
    const { unmount: unmountReader } = renderWithSWR(<ComprehensionReaderView paperId="p1" />);
    await waitFor(() => expect(screen.getByText("Calibrate")).toBeInTheDocument());
    expect(screen.queryByText(/5-Section Comprehension/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Comprehension Reader/i)).not.toBeInTheDocument();
    expect(screen.getByText("Undergraduate")).toBeInTheDocument();
    expect(screen.getByText("Conceptual")).toBeInTheDocument();
    unmountReader();

    // #20 NotesDrawer
    const { container: notesContainer, unmount: unmountNotes } = render(
      <NotesDrawer paperId="p1" isOpen={true} onClose={vi.fn()} />
    );
    await waitFor(() => expect(mockListTemplates).toHaveBeenCalled());
    expect(screen.queryByText(/Markdown \+ KaTeX/i)).not.toBeInTheDocument();
    expect(notesContainer.querySelectorAll("select")).toHaveLength(0);
    unmountNotes();

    // #22 MathIntuitionView
    const { unmount: unmountMath } = renderWithSWR(<MathIntuitionView paperId="p1" />);
    await waitFor(() => expect(screen.getByRole("heading", { name: "Mathematical Intuition" })).toBeInTheDocument());
    expect(screen.queryByText(/Emerald Facet/i)).not.toBeInTheDocument();
    unmountMath();

    // #25 FutureWorkView
    const { unmount: unmountFuture } = renderWithSWR(<FutureWorkView paperId="p1" />);
    await waitFor(() =>
      expect(screen.getByRole("heading", { name: /Future Work & Research Gaps/i })).toBeInTheDocument()
    );
    expect(screen.queryByText(/Ruby Horizon/i)).not.toBeInTheDocument();
    unmountFuture();

    // #27 & #28 SettingsPage
    const { container: settingsContainer } = renderWithSWR(<SettingsPage />);
    await waitFor(() => expect(mockListTemplates).toHaveBeenCalled());
    expect(screen.queryByText(/Studio Calibration/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Profile Calibration:/i)).not.toBeInTheDocument();
    expect(screen.queryByText("1458f199674d4734")).not.toBeInTheDocument();
    expect(settingsContainer.querySelectorAll("select")).toHaveLength(0);

    fireEvent.click(screen.getByTestId("settings-academic-level"));
    fireEvent.click(screen.getByRole("option", { name: "PhD" }));
    fireEvent.click(screen.getByTestId("settings-save-profile-btn"));
    await waitFor(() => expect(screen.getByTestId("settings-profile-saved")).toBeInTheDocument());
  });

  it("#15: PrismSelect supports keyboard navigation, outside click dismissal, and Escape isolation inside UploadPaperModal", async () => {
    const onChange = vi.fn();
    const { unmount } = render(
      <div>
        <div data-testid="outside">Outside</div>
        <PrismSelect
          testId="custom-select"
          ariaLabel="Choice"
          value="a"
          onChange={onChange}
          options={[
            { value: "a", label: "Alpha" },
            { value: "b", label: "Beta" },
            { value: "c", label: "Gamma" },
          ]}
        />
      </div>
    );

    const trigger = screen.getByTestId("custom-select");
    fireEvent.keyDown(trigger, { key: "ArrowDown" });
    expect(screen.getByRole("listbox")).toBeInTheDocument();

    fireEvent.keyDown(trigger, { key: "ArrowDown" });
    fireEvent.keyDown(trigger, { key: "Enter" });
    expect(onChange).toHaveBeenCalledWith("b");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();

    fireEvent.click(trigger);
    expect(screen.getByRole("listbox")).toBeInTheDocument();
    fireEvent.mouseDown(screen.getByTestId("outside"));
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
    unmount();

    // Escape closes open PrismSelect without closing UploadPaperModal
    const onCloseModal = vi.fn();
    render(<UploadPaperModal isOpen={true} onClose={onCloseModal} />);
    await waitFor(() => expect(mockGetFolderTree).toHaveBeenCalled());

    const modalCombo = screen.getByTestId("upload-folder-select");
    fireEvent.click(modalCombo);
    expect(screen.getByRole("listbox")).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
    expect(onCloseModal).not.toHaveBeenCalled();

    // Second Escape closes the modal once dropdown is closed
    fireEvent.keyDown(window, { key: "Escape" });
    expect(onCloseModal).toHaveBeenCalledTimes(1);
  });
});
