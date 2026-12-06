import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import UploadPaperModal from "@/components/ui/UploadPaperModal";

const mockPush = vi.fn();
const mockUploadPaper = vi.fn();
const mockImportPaper = vi.fn();
const mockSelectPaper = vi.fn();
const mockGetFolderTree = vi.fn();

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
  };
});

describe("UploadPaperModal", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockGetFolderTree.mockResolvedValue({
      topics: [
        {
          id: "t1",
          name: "Computer Vision",
          paper_count: 1,
          created_at: "2026-01-01T00:00:00Z",
          years: [{ id: "y1", user_id: "u1", parent_id: "t1", folder_type: "YEAR", name: "2026", paper_count: 1, created_at: "2026-01-01T00:00:00Z" }],
        },
      ],
      unfiled_count: 0,
    });
  });

  it("rejects non-PDF files client-side and lists manual Topic/Year options", async () => {
    render(<UploadPaperModal isOpen={true} onClose={vi.fn()} />);

    await waitFor(() => {
      expect(screen.getByText("Computer Vision / 2026")).toBeInTheDocument();
    });

    const input = screen.getByTestId("upload-file-input") as HTMLInputElement;
    const badFile = new File(["plain text"], "notes.txt", { type: "text/plain" });
    fireEvent.change(input, { target: { files: [badFile] } });

    expect(screen.getByTestId("upload-error")).toHaveTextContent("Only PDF files are supported.");
  });

  it("renders duplicate 409 conflict banner with existing paper action", async () => {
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
    const pdfFile = new File(["%PDF-1.4\n%%EOF"], "paper.pdf", { type: "application/pdf" });
    fireEvent.change(input, { target: { files: [pdfFile] } });
    fireEvent.click(screen.getByTestId("upload-submit"));

    await waitFor(() => {
      expect(screen.getByTestId("upload-duplicate-banner")).toHaveTextContent("Attention Is All You Need");
    });
  });
});
