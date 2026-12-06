import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import SafeDeleteFolderModal from "@/components/bank/SafeDeleteFolderModal";

describe("SafeDeleteFolderModal", () => {
  const sampleImpact = {
    folder_id: "yr-2026",
    deleted: false,
    papers_affected: 3,
    project_links_affected: 5,
    notes_affected: 2,
    message: "Folder contains 3 papers.",
  };

  it("displays exact impact counts and triggers all 3 actions", () => {
    const onCancel = vi.fn();
    const onConfirm = vi.fn();

    render(
      <SafeDeleteFolderModal
        folderName="Computer Vision / 2026"
        impact={sampleImpact}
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
