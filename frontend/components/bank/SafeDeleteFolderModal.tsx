"use client";

import type { FolderDeleteImpact } from "@/lib/api";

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
  if (!impact) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4 font-sans">
      <div className="bg-white rounded-2xl border border-[#E5E7EB] shadow-xl max-w-md w-full p-6">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="w-9 h-9 rounded-xl bg-[#FFF1EB] text-[#F05A28] flex items-center justify-center">
            <span className="material-symbols-outlined text-[20px]">warning</span>
          </div>
          <h3 className="text-base font-bold text-[#171717]">Delete &ldquo;{folderName}&rdquo;?</h3>
        </div>

        <p className="text-xs text-[#646873] leading-relaxed mb-4">
          This folder is not empty. Choose what should happen to its contents before deleting it:
        </p>

        <div className="grid grid-cols-3 gap-2 mb-5 text-center bg-[#F7F8FA] p-3 rounded-xl border border-[#E5E7EB]">
          <div>
            <p className="text-lg font-bold text-[#171717]">{impact.papers_affected}</p>
            <p className="text-[11px] text-[#646873]">Papers</p>
          </div>
          <div>
            <p className="text-lg font-bold text-[#2585F4]">{impact.project_links_affected}</p>
            <p className="text-[11px] text-[#646873]">Project Links</p>
          </div>
          <div>
            <p className="text-lg font-bold text-[#7B3FF2]">{impact.notes_affected}</p>
            <p className="text-[11px] text-[#646873]">Notes</p>
          </div>
        </div>

        <div className="flex flex-col gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => onConfirm("move_to_unfiled")}
            className="w-full py-2.5 px-4 rounded-xl bg-[#2585F4] hover:bg-[#1c72d8] text-white text-xs font-semibold cursor-pointer"
          >
            Move Papers to Unfiled & Delete Folder
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => onConfirm("delete_papers")}
            className="w-full py-2.5 px-4 rounded-xl bg-[#FFF1EB] hover:bg-[#ffe3d6] text-[#F05A28] text-xs font-semibold cursor-pointer"
          >
            Permanently Delete Folder & Papers
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={onCancel}
            className="w-full py-2 px-4 rounded-xl border border-[#E5E7EB] text-xs font-medium text-[#646873] hover:text-[#171717] cursor-pointer"
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
}
