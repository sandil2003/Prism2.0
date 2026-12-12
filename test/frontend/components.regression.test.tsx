import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import MathMarkdown from "@/components/ui/MathMarkdown";
import SafeDeleteFolderModal from "@/components/bank/SafeDeleteFolderModal";
import UploadPaperModal from "@/components/ui/UploadPaperModal";
import NotesDrawer from "@/components/notes/NotesDrawer";
import CitationMapView from "@/components/papers/CitationMapView";
import MathIntuitionView from "@/components/papers/MathIntuitionView";
import Sidebar from "@/components/layout/Sidebar";
import { JobProgressProvider, useJobProgress } from "@/lib/context/JobProgressContext";

const mockPush = vi.fn();
const mockUploadPaper = vi.fn();
const mockImportPaper = vi.fn();
const mockSelectPaper = vi.fn();
const mockGetFolderTree = vi.fn();
const mockListTemplates = vi.fn();
const mockListPaperNotes = vi.fn();
const mockUpdateNote = vi.fn();
const mockCreateNote = vi.fn();
const mockReextractCitations = vi.fn();
const mockUsePaper = vi.fn();
const mockUsePaperCitations = vi.fn();
const mockUseAnalysisResult = vi.fn();
const mockMutate = vi.fn();
const mockGetActiveJob = vi.fn();
const mockGetJobStatus = vi.fn();
const mockStreamJobEvents = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush }),
  usePathname: () => "/dashboard",
}));

vi.mock("@/lib/context/AuthContext", () => ({
  useAuth: () => ({
    isAuthenticated: true,
    isAuthLoading: false,
    user: { id: "u1", email: "researcher@prism.test", name: "Researcher" },
  }),
}));

vi.mock("swr", async () => {
  const actual = await vi.importActual<typeof import("swr")>("swr");
  return {
    ...actual,
    useSWRConfig: () => ({ mutate: mockMutate }),
  };
});

vi.mock("@/lib/api/hooks", () => ({
  SWR_KEYS: {
    citations: (id: string) => `/papers/${id}/citations`,
  },
  usePaper: (...args: unknown[]) => mockUsePaper(...args),
  usePaperCitations: (...args: unknown[]) => mockUsePaperCitations(...args),
  useAnalysisResult: (...args: unknown[]) => mockUseAnalysisResult(...args),
}));

vi.mock("@/lib/context/PaperContext", () => ({
  usePaperContext: () => ({
    papers: [],
    selectedPaperId: "p1",
    uploadPaper: mockUploadPaper,
    importPaper: mockImportPaper,
    selectPaper: mockSelectPaper,
  }),
}));

vi.mock("@/lib/api", async () => {
  class MockApiError extends Error {
    status: number;
    detail: unknown;
    constructor(message: string, status: number, detail?: unknown) {
      super(message);
      this.status = status;
      this.detail = detail;
    }
  }
  return {
    ApiError: MockApiError,
    bankApi: {
      getFolderTree: () => mockGetFolderTree(),
    },
    noteApi: {
      listTemplates: () => mockListTemplates(),
      listPaperNotes: () => mockListPaperNotes(),
      updateNote: (...args: unknown[]) => mockUpdateNote(...args),
      createNote: (...args: unknown[]) => mockCreateNote(...args),
      deleteNote: vi.fn(),
      exportNote: vi.fn(),
    },
    paperApi: {
      getSections: vi.fn().mockResolvedValue([]),
      reextractCitations: (...args: unknown[]) => mockReextractCitations(...args),
    },
    jobApi: {
      getActive: () => mockGetActiveJob(),
      getStatus: (...args: unknown[]) => mockGetJobStatus(...args),
      streamEvents: (...args: unknown[]) => mockStreamJobEvents(...args),
    },
    projectApi: {
      list: vi.fn().mockResolvedValue([]),
    },
    triggerBlobDownload: vi.fn(),
  };
});

describe("MathMarkdown Regression", () => {
  it("renders inline and block KaTeX without errors and handles empty input", () => {
    const { container } = render(
      <MathMarkdown content={"Inline $E=mc^2$ and block:\n\n$$\\text{Attention}(Q, K, V)$$\n\n- Point **one**"} />
    );
    expect(screen.getByText("one")).toBeInTheDocument();
    expect(container.querySelectorAll(".katex").length).toBeGreaterThanOrEqual(2);
    expect(container.querySelectorAll(".katex-error").length).toBe(0);

    const { container: empty } = render(<MathMarkdown content="" />);
    expect(empty.firstChild).toBeNull();
  });
});

describe("SafeDeleteFolderModal Regression", () => {
  it("renders impact counts and wires move_to_unfiled, delete_papers, and cancel actions", () => {
    const onCancel = vi.fn();
    const onConfirm = vi.fn();
    render(
      <SafeDeleteFolderModal
        folderName="Computer Vision / 2026"
        impact={{
          folder_id: "yr-2026",
          deleted: false,
          papers_affected: 3,
          project_links_affected: 5,
          notes_affected: 2,
          message: "Folder contains 3 papers.",
        }}
        busy={false}
        onCancel={onCancel}
        onConfirm={onConfirm}
      />
    );

    expect(screen.getByTestId("safe-delete-modal")).toBeInTheDocument();
    expect(screen.getByText("3")).toBeInTheDocument();
    expect(screen.getByText("5")).toBeInTheDocument();
    expect(screen.getByText("2")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("safe-delete-move-unfiled"));
    expect(onConfirm).toHaveBeenCalledWith("move_to_unfiled");

    fireEvent.click(screen.getByTestId("safe-delete-permanent"));
    expect(onConfirm).toHaveBeenCalledWith("delete_papers");

    fireEvent.click(screen.getByTestId("safe-delete-cancel"));
    expect(onCancel).toHaveBeenCalledTimes(1);
  });
});

describe("UploadPaperModal Regression", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetFolderTree.mockResolvedValue({
      topics: [
        {
          id: "t1",
          name: "Computer Vision",
          paper_count: 1,
          created_at: "2026-01-01T00:00:00Z",
          years: [
            {
              id: "y1",
              user_id: "u1",
              parent_id: "t1",
              folder_type: "YEAR",
              name: "2026",
              paper_count: 1,
              created_at: "2026-01-01T00:00:00Z",
            },
          ],
        },
      ],
      unfiled_count: 0,
    });
  });

  it("rejects non-PDF files client-side and lists manual Topic/Year folders", async () => {
    render(<UploadPaperModal isOpen={true} onClose={vi.fn()} />);
    await waitFor(() => expect(mockGetFolderTree).toHaveBeenCalled());
    fireEvent.click(screen.getByTestId("upload-folder-select"));
    await waitFor(() =>
      expect(screen.getByRole("option", { name: "Computer Vision / 2026" })).toBeInTheDocument()
    );

    const input = screen.getByTestId("upload-file-input") as HTMLInputElement;
    fireEvent.change(input, { target: { files: [new File(["plain"], "notes.txt", { type: "text/plain" })] } });
    expect(screen.getByTestId("upload-error")).toHaveTextContent("Only PDF files are supported.");
  });

  it("displays duplicate 409 conflict banner with existing paper title", async () => {
    const { ApiError } = await import("@/lib/api");
    mockUploadPaper.mockRejectedValueOnce(
      new ApiError("Duplicate", 409, {
        message: "Already exists",
        existing_paper_id: "p-existing",
        existing_title: "Attention Is All You Need",
        folder_id: "y1",
      })
    );

    render(<UploadPaperModal isOpen={true} onClose={vi.fn()} />);
    await waitFor(() => expect(screen.getByTestId("upload-folder-select")).toBeInTheDocument());

    const input = screen.getByTestId("upload-file-input") as HTMLInputElement;
    fireEvent.change(input, { target: { files: [new File(["%PDF-1.4\n%%EOF"], "paper.pdf", { type: "application/pdf" })] } });
    fireEvent.click(screen.getByTestId("upload-submit"));

    await waitFor(() => {
      expect(screen.getByTestId("upload-duplicate-banner")).toHaveTextContent("Attention Is All You Need");
    });
  });
});

describe("NotesDrawer Regression", () => {
  const sampleNote = {
    id: "n1",
    user_id: "u1",
    paper_id: "p1",
    template_id: "tpl-default",
    section_id: null,
    project_id: null,
    title: "Test Structured Note",
    template_version: 1,
    template_snapshot: [
      {
        field_id: "problem_statement",
        label: "Problem Statement & Motivation",
        helper_prompt: "What problem does this paper solve?",
        field_type: "markdown",
        required: true,
      },
    ],
    content_json: { problem_statement: "Initial $x^2$" },
    rendered_markdown: "",
    revision: 1,
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
  };

  beforeEach(() => {
    vi.clearAllMocks();
    mockListTemplates.mockResolvedValue([
      {
        id: "tpl-default",
        user_id: null,
        name: "Standard Academic Summary",
        description: "7-section default",
        is_system_preset: true,
        is_default: true,
        version: 1,
        fields_schema: sampleNote.template_snapshot,
        created_at: "2026-01-01T00:00:00Z",
      },
    ]);
    mockListPaperNotes.mockResolvedValue([sampleNote]);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("toggles KaTeX preview and surfaces Conflict state on 409 auto-save mismatch", async () => {
    const { ApiError } = await import("@/lib/api");
    mockUpdateNote.mockRejectedValueOnce(new ApiError("Revision mismatch", 409));

    render(<NotesDrawer paperId="p1" isOpen={true} onClose={vi.fn()} />);
    await waitFor(() => expect(screen.getByTestId("note-save-state")).toHaveTextContent("Saved v1"));

    fireEvent.click(screen.getByTestId("note-preview-toggle"));
    expect(document.querySelectorAll(".katex").length).toBeGreaterThanOrEqual(1);
    fireEvent.click(screen.getByTestId("note-preview-toggle"));

    vi.useFakeTimers();
    const textarea = screen.getByPlaceholderText("Write Markdown or $LaTeX$ math...");
    fireEvent.change(textarea, { target: { value: "Concurrent stale edit" } });
    expect(screen.getByTestId("note-save-state")).toHaveTextContent("Saving...");

    await act(async () => {
      await vi.advanceTimersByTimeAsync(1300);
    });
    expect(screen.getByTestId("note-save-state")).toHaveTextContent("Conflict");
  });
});

describe("CitationMapView Regression", () => {
  const sampleCitations = Array.from({ length: 24 }, (_, idx) => ({
    id: `c-${idx + 1}`,
    paper_id: "p1",
    citation_key: `[${idx + 1}]`,
    title: `Referenced Paper Number ${idx + 1}`,
    authors: [`Author ${idx + 1}`],
    year: 2001 + idx,
    venue: "NeurIPS",
    doi: `10.1000/ref-${idx + 1}`,
    url: `https://example.org/ref-${idx + 1}`,
    raw_reference: `[${idx + 1}] Author ${idx + 1}. Referenced Paper Number ${idx + 1}. NeurIPS, ${2001 + idx}.`,
    citation_context: `Discussed in relation to method [${idx + 1}].`,
  }));

  beforeEach(() => {
    vi.clearAllMocks();
    mockUsePaper.mockReturnValue({
      data: {
        id: "p1",
        title: "Attention Is All You Need",
        authors: ["Ashish Vaswani"],
        file_size_bytes: 1024,
        page_count: 15,
        publication_year: 2017,
        venue: "NeurIPS",
        created_at: "2026-01-01T00:00:00Z",
      },
      isLoading: false,
    });
    mockUsePaperCitations.mockReturnValue({
      data: sampleCitations,
      isLoading: false,
    });
    mockReextractCitations.mockResolvedValue(sampleCitations);
    mockGetActiveJob.mockResolvedValue(null);
  });

  it("freezes Citation Map with a Coming Soon badge in both CitationMapView and Sidebar by default", () => {
    render(
      <JobProgressProvider>
        <Sidebar />
        <CitationMapView paperId="p1" />
      </JobProgressProvider>
    );

    const sidebarItem = screen.getByTestId("sidebar-citation-map-coming-soon");
    expect(sidebarItem).toHaveAttribute("aria-disabled", "true");
    expect(sidebarItem).toHaveTextContent("Citation Map");
    expect(sidebarItem).toHaveTextContent("Coming Soon");
    expect(sidebarItem.closest("a")).toBeNull();

    const frozenPage = screen.getByTestId("citation-map-coming-soon");
    expect(frozenPage).toBeInTheDocument();
    expect(frozenPage).toHaveTextContent("Coming Soon");
  });

  it("renders all 24 citations in both list and multi-ring constellation without an 8-node cap", () => {
    render(<CitationMapView paperId="p1" forceEnabled />);
    expect(screen.getByTestId("citations-count")).toHaveTextContent("24 references");
    expect(screen.getByText("Referenced Paper Number 24")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Lineage Constellation/i }));
    const node20 = screen.getByTestId("constellation-node-19");
    expect(node20).toBeInTheDocument();

    fireEvent.click(node20);
    expect(screen.getByRole("heading", { name: "Referenced Paper Number 20" })).toBeInTheDocument();
  });

  it("filters constellation and list via search and invokes re-extract endpoint", async () => {
    render(<CitationMapView paperId="p1" forceEnabled />);
    const searchInput = screen.getByPlaceholderText("Search citations...");
    fireEvent.change(searchInput, { target: { value: "Number 22" } });

    expect(screen.getByTestId("citations-count")).toHaveTextContent("Showing 1 of 24 references");
    expect(screen.getByText("Referenced Paper Number 22")).toBeInTheDocument();
    expect(screen.queryByText("Referenced Paper Number 1")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Lineage Constellation/i }));
    expect(screen.getByTestId("constellation-node-0")).toHaveTextContent("[22]");

    fireEvent.click(screen.getByTestId("reextract-citations-btn"));
    await waitFor(() => {
      expect(mockReextractCitations).toHaveBeenCalledWith("p1");
      expect(mockMutate).toHaveBeenCalledWith("/papers/p1/citations", sampleCitations, false);
    });
  });
});

function JobStatusProbe() {
  const { activeJob } = useJobProgress();
  if (!activeJob) return <div data-testid="job-probe-empty">idle</div>;
  return (
    <div data-testid="job-probe-card">
      <span>{activeJob.status}</span>
      <span>{Math.round(activeJob.progress)}%</span>
      <span>{activeJob.currentStep}</span>
    </div>
  );
}

describe("JobProgressProvider Reload Hydration Regression", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetActiveJob.mockResolvedValue({
      id: "job-active-1",
      paper_id: "p-lora",
      status: "DOCLING_PARSING",
      current_step: "Parsing PDF layout, tables & figures...",
      progress_percentage: 15,
      started_at: "2026-12-12T09:06:34Z",
    });
    mockStreamJobEvents.mockImplementation(
      (_jobId: string, onProgress: (ev: { status: string; current_step: string; progress_percentage: number }) => void) => {
        onProgress({
          status: "DOCLING_PARSING",
          current_step: "Parsing PDF layout, tables & figures...",
          progress_percentage: 15,
        });
        return new Promise(() => undefined);
      }
    );
  });

  it("re-hydrates active DOCLING_PARSING card automatically on mount after page reload", async () => {
    render(
      <JobProgressProvider>
        <JobStatusProbe />
      </JobProgressProvider>
    );

    await waitFor(() => {
      expect(mockGetActiveJob).toHaveBeenCalledTimes(1);
      expect(screen.getByTestId("job-probe-card")).toBeInTheDocument();
    });
    expect(screen.getByText("DOCLING_PARSING")).toBeInTheDocument();
    expect(screen.getByText("15%")).toBeInTheDocument();
    expect(screen.getByText("Parsing PDF layout, tables & figures...")).toBeInTheDocument();
    expect(mockStreamJobEvents).toHaveBeenCalledWith("job-active-1", expect.any(Function), expect.any(AbortSignal));
  });
});

describe("MathIntuitionView Regression", () => {
  const basePaper = {
    id: "p1",
    title: "LoRA: Low-Rank Adaptation",
    authors: ["Edward Hu"],
    file_size_bytes: 1024,
    page_count: 12,
    publication_year: 2021,
    venue: "ICLR",
    status: "COMPLETED",
    created_at: "2026-01-01T00:00:00Z",
  };

  beforeEach(() => {
    vi.clearAllMocks();
    mockUsePaper.mockReturnValue({ data: basePaper, isLoading: false });
  });

  it("renders every equation analysis capped at 10 plus tool-rendered SVG visualizations without hardcoded demos", () => {
    const equations = Array.from({ length: 12 }, (_, idx) => ({
      equation_id: `eq_${idx + 1}`,
      equation_number: `Eq. ${idx + 1}`,
      latex: `W_${idx + 1} = W_0 + B_${idx + 1} A_${idx + 1}`,
      meaning: `Low-rank update equation ${idx + 1}`,
      variables: [{ symbol: "B", meaning: "Down-projection", role_or_impact: "Reduces rank" }],
      what_it_calculates: `Rank-constrained delta ${idx + 1}`,
      why_used: "Parameter efficiency",
      mathematical_intuition: `Intuition for equation ${idx + 1}`,
      parameter_effects: "Lower rank saves memory",
      methodology_connection: "Adapter injection",
    }));

    mockUseAnalysisResult.mockReturnValue({
      data: {
        paper_id: "p1",
        title: basePaper.title,
        section_count: 4,
        thinking_mode: "off",
        figures: [],
        section_overview: { paper_title: basePaper.title, high_level_summary: "Summary", sections: [] },
        math_visuals: {
          overall_mathematical_intuition: "Low-rank updates freeze pretrained weights.",
          equations,
          visualizations: [
            {
              type: "function",
              title: "Rank Efficiency Curve",
              description: "Trainable parameters vs. rank r",
              svg_content: "<svg data-testid='rendered-tool-svg'><path d='M0 0 L10 10'/></svg>",
            },
          ],
        },
        related_research: {
          related_works: [],
          author_stated_gaps: [],
          prism_inferred_gaps: [],
          future_directions: [],
        },
        validation_status: { passed: true, confidence: 1, issues: [], suggested_corrections: [] },
        created_at: "2026-01-01T00:00:00Z",
      },
      isLoading: false,
    });

    render(<MathIntuitionView paperId="p1" />);
    expect(screen.getByText("Back to Summary")).toBeInTheDocument();
    expect(screen.getByTestId("equations-count")).toHaveTextContent("10 / 10 max");
    expect(screen.getAllByTestId("equation-analysis-card")).toHaveLength(10);
    expect(screen.getByText("Low-rank update equation 10")).toBeInTheDocument();
    expect(screen.queryByText("Low-rank update equation 11")).not.toBeInTheDocument();
    expect(screen.getByTestId("math-visualizations-section")).toBeInTheDocument();
    expect(screen.getByTestId("rendered-tool-svg")).toBeInTheDocument();
    expect(screen.queryByText("Spectral Attention Weight Matrix")).not.toBeInTheDocument();
  });

  it("renders user-friendly Docling error and empty notices instead of hardcoded fallback equations", () => {
    mockUsePaper.mockReturnValue({ data: { ...basePaper, status: "FAILED" }, isLoading: false });
    mockUseAnalysisResult.mockReturnValue({ data: null, isLoading: false });

    const { rerender } = render(<MathIntuitionView paperId="p1" />);
    expect(screen.getByTestId("math-docling-error")).toBeInTheDocument();
    expect(screen.getByText(/Docling failed to parse this document/i)).toBeInTheDocument();

    mockUsePaper.mockReturnValue({ data: basePaper, isLoading: false });
    mockUseAnalysisResult.mockReturnValue({
      data: {
        paper_id: "p1",
        title: basePaper.title,
        section_count: 4,
        thinking_mode: "off",
        figures: [],
        section_overview: { paper_title: basePaper.title, high_level_summary: "Summary", sections: [] },
        math_visuals: { overall_mathematical_intuition: "", equations: [], visualizations: [] },
        related_research: {
          related_works: [],
          author_stated_gaps: [],
          prism_inferred_gaps: [],
          future_directions: [],
        },
        validation_status: { passed: true, confidence: 1, issues: [], suggested_corrections: [] },
        created_at: "2026-01-01T00:00:00Z",
      },
      isLoading: false,
    });

    rerender(<MathIntuitionView paperId="p1" />);
    expect(screen.getByTestId("math-no-equations")).toBeInTheDocument();
    expect(screen.queryByText(/Attention\(Q, K, V\)/)).not.toBeInTheDocument();
  });
});
