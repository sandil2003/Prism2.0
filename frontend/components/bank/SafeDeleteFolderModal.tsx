"use client";

import { useEffect } from "react";
import type { FolderDeleteImpact } from "@/lib/api";
import PrismIcon from "@/components/ui/PrismIcon";

interface SafeDeleteFolderModalProps {
  folderName: string;
  impact: FolderDeleteImpact | null;
  busy: boolean;
  onCancel: () => void;
  onConfirm: (mode: "move_to_unfiled" | "delete_papers") => void;
}

export default function SafeDeleteFolderModal({
  folderName,
  impact,
  busy,
  onCancel,
  onConfirm,
}: SafeDeleteFolderModalProps) {
  useEffect(() => {
    if (!impact) return;
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape" && !busy) {
        onCancel();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [impact, busy, onCancel]);

  if (!impact) return null;

  return (
    <div
      data-testid="safe-delete-modal"
      onClick={(e) => {
        if (e.target === e.currentTarget && !busy) {
          onCancel();
        }
      }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#161B26]/45 backdrop-blur-xs p-4 font-sans"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="safe-delete-modal-title"
        className="bg-white rounded-[28px] border border-[#E8E6DF] shadow-2xl max-w-md w-full p-7"
      >
        <div className="flex items-center gap-3 mb-4">
          <div className="w-11 h-11 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[#BF1E4B] flex items-center justify-center shrink-0">
            <PrismIcon name="warning" size={22} />
          </div>
          <h3 id="safe-delete-modal-title" className="font-editorial text-xl font-semibold text-[#161B26]">
            Delete &ldquo;{folderName}&rdquo;?
          </h3>
        </div>

        <p className="text-[14px] text-[#4A5468] leading-relaxed mb-5">
          This folder is not empty. Choose what should happen to its contents before deleting it:
        </p>

        <div className="grid grid-cols-3 gap-3 mb-6 text-center bg-[#FAF9F6] p-4 rounded-2xl border border-[#E8E6DF]">
          <div>
            <p className="font-editorial text-2xl font-semibold text-[#161B26]">
              {impact.papers_affected}
            </p>
            <p className="text-[13px] text-[#4A5468]">Papers</p>
          </div>
          <div>
            <p className="font-editorial text-2xl font-semibold text-[#248FAD]">
              {impact.project_links_affected}
            </p>
            <p className="text-[13px] text-[#4A5468]">Links</p>
          </div>
          <div>
            <p className="font-editorial text-2xl font-semibold text-[#0F7E4A]">
              {impact.notes_affected}
            </p>
            <p className="text-[13px] text-[#4A5468]">Notes</p>
          </div>
        </div>

        <div className="flex flex-col gap-2.5">
          <button
            data-testid="safe-delete-move-unfiled"
            type="button"
            disabled={busy}
            onClick={() => onConfirm("move_to_unfiled")}
            className="w-full min-h-[44px] py-2.5 px-4 rounded-2xl bg-[#248FAD] hover:bg-[#14667D] text-white text-[14px] font-semibold transition-colors cursor-pointer"
          >
            Move Papers to Unfiled &amp; Delete Folder
          </button>
          <button
            data-testid="safe-delete-permanent"
            type="button"
            disabled={busy}
            onClick={() => onConfirm("delete_papers")}
            className="w-full min-h-[44px] py-2.5 px-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] hover:bg-[#FCE2EB] text-[#931338] text-[14px] font-semibold transition-colors cursor-pointer"
          >
            Permanently Delete Folder &amp; Papers
          </button>
          <button
            data-testid="safe-delete-cancel"
            type="button"
            disabled={busy}
            onClick={onCancel}
            className="w-full min-h-[42px] py-2 px-4 rounded-2xl border border-[#E8E6DF] text-[14px] font-medium text-[#4A5468] hover:text-[#161B26] cursor-pointer"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
