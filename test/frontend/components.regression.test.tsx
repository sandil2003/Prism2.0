import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import MathMarkdown from "@/components/ui/MathMarkdown";
import SafeDeleteFolderModal from "@/components/bank/SafeDeleteFolderModal";
import UploadPaperModal from "@/components/ui/UploadPaperModal";
import NotesDrawer from "@/components/notes/NotesDrawer";

const mockPush = vi.fn();
const mockUploadPaper = vi.fn();
const mockImportPaper = vi.fn();
const mockSelectPaper = vi.fn();
const mockGetFolderTree = vi.fn();
const mockListTemplates = vi.fn();
const mockListPaperNotes = vi.fn();
const mockUpdateNote = vi.fn();
const mockCreateNote = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mockPush }),
}));

vi.mock("@/lib/context/PaperContext", () => ({
  usePaperContext: () => ({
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
    await waitFor(() => expect(screen.getByText("Computer Vision / 2026")).toBeInTheDocument());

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
