import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import NotesDrawer from "@/components/notes/NotesDrawer";

const mockListTemplates = vi.fn();
const mockListPaperNotes = vi.fn();
const mockUpdateNote = vi.fn();
const mockCreateNote = vi.fn();

vi.mock("@/lib/api", async () => {
  class MockApiError extends Error {
    status: number;
    constructor(message: string, status: number) {
      super(message);
      this.status = status;
    }
  }
  return {
    ApiError: MockApiError,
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

describe("NotesDrawer", () => {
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

  it("renders note fields, toggles KaTeX preview, and transitions auto-save conflict on 409", async () => {
    const { ApiError } = await import("@/lib/api");
    mockUpdateNote.mockRejectedValueOnce(new ApiError("Revision mismatch", 409));

    render(<NotesDrawer paperId="p1" isOpen={true} onClose={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByTestId("note-save-state")).toHaveTextContent("Saved v1");
    });

    // Switch to KaTeX preview and back
    fireEvent.click(screen.getByTestId("note-preview-toggle"));
    expect(document.querySelectorAll(".katex").length).toBeGreaterThanOrEqual(1);
    fireEvent.click(screen.getByTestId("note-preview-toggle"));

    // Edit field and trigger debounced auto-save -> 409 conflict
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
