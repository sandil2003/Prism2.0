"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, bankApi, type DuplicatePaperDetail, type FolderTreeResponse } from "@/lib/api";
import { usePaperContext } from "@/lib/context/PaperContext";

interface UploadPaperModalProps {
  isOpen: boolean;
  onClose: () => void;
  defaultFolderId?: string | null;
}

export default function UploadPaperModal({ isOpen, onClose, defaultFolderId = null }: UploadPaperModalProps) {
  const router = useRouter();
  const { uploadPaper, importPaper, selectPaper } = usePaperContext();

  const [mode, setMode] = useState<"upload" | "import">("upload");
  const [file, setFile] = useState<File | null>(null);
  const [sourceInput, setSourceInput] = useState("");
  const [selectedFolderId, setSelectedFolderId] = useState<string>(defaultFolderId || "");
  const [tree, setTree] = useState<FolderTreeResponse | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [duplicate, setDuplicate] = useState<DuplicatePaperDetail | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!isOpen) return;
    let active = true;
    bankApi
      .getFolderTree()
      .then((res) => {
        if (!active) return;
        setTree(res);
        setSelectedFolderId(defaultFolderId || "");
        setError(null);
        setDuplicate(null);
      })
      .catch(() => null);
    return () => {
      active = false;
    };
  }, [isOpen, defaultFolderId]);

  if (!isOpen) return null;

  const yearOptions =
    tree?.topics.flatMap((topic) =>
      topic.years.map((yr) => ({ id: yr.id, label: `${topic.name} / ${yr.name}` }))
    ) || [];

  const handleFile = (picked: File) => {
    if (!picked.name.toLowerCase().endsWith(".pdf")) {
      setError("Only PDF files are supported.");
      return;
    }
    setError(null);
    setDuplicate(null);
    setFile(picked);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setDuplicate(null);
    setSubmitting(true);
    try {
      const folderArg = selectedFolderId || null;
      if (mode === "upload") {
        if (!file) return;
        await uploadPaper(file, folderArg);
      } else {
        if (!sourceInput.trim()) return;
        await importPaper(sourceInput.trim(), folderArg);
      }
      setFile(null);
      setSourceInput("");
      onClose();
      router.push("/summary");
    } catch (err: unknown) {
      if (err instanceof ApiError && err.status === 409 && err.detail && typeof err.detail === "object") {
        setDuplicate(err.detail as DuplicatePaperDetail);
      } else {
        setError(err instanceof Error ? err.message : "Failed to process paper.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4 font-sans">
      <div className="bg-white rounded-2xl border border-[#E5E7EB] shadow-xl max-w-lg w-full p-6 md:p-8">
        <div className="flex justify-between items-start mb-5">
          <div>
            <h3 className="text-lg font-bold text-[#171717]">Add Research Paper</h3>
            <p className="text-xs text-[#646873] mt-0.5">
              Parses via Docling and builds your 4–5 Section Comprehension Document.
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-[#9CA3AF] hover:text-[#171717] p-1 rounded-lg hover:bg-[#F7F8FA] cursor-pointer"
          >
            <span className="material-symbols-outlined text-[20px]">close</span>
          </button>
        </div>

        {/* Mode Toggle */}
        <div className="grid grid-cols-2 gap-1.5 p-1 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl mb-5">
          <button
            type="button"
            onClick={() => { setMode("upload"); setError(null); setDuplicate(null); }}
            className={`py-2 text-xs font-semibold rounded-lg transition-colors cursor-pointer ${
              mode === "upload" ? "bg-white text-[#171717] shadow-2xs" : "text-[#646873]"
            }`}
          >
            Upload PDF
          </button>
          <button
            type="button"
            onClick={() => { setMode("import"); setError(null); setDuplicate(null); }}
            className={`py-2 text-xs font-semibold rounded-lg transition-colors cursor-pointer ${
              mode === "import" ? "bg-white text-[#171717] shadow-2xs" : "text-[#646873]"
            }`}
          >
            Import arXiv / DOI
          </button>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-xl bg-[#FFF1EB] border border-[#F05A28]/30 text-xs text-[#171717] flex items-center gap-2">
            <span className="material-symbols-outlined text-[16px] text-[#F05A28]">error</span>
            <span>{error}</span>
          </div>
        )}

        {duplicate && (
          <div className="mb-4 p-3.5 rounded-xl bg-[#FFF1EB] border border-[#F05A28]/40 text-xs">
            <p className="font-semibold text-[#171717] mb-1">Duplicate PDF Detected</p>
            <p className="text-[#646873] mb-2.5">
              &ldquo;{duplicate.existing_title}&rdquo; is already in your Paper Bank.
            </p>
            <button
              type="button"
              onClick={() => {
                selectPaper(duplicate.existing_paper_id);
                onClose();
                router.push("/summary");
              }}
              className="px-3.5 py-1.5 rounded-full bg-[#F05A28] text-white font-semibold cursor-pointer"
            >
              Open Existing Paper
            </button>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "upload" ? (
            <div
              onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setIsDragging(false);
                if (e.dataTransfer.files?.[0]) handleFile(e.dataTransfer.files[0]);
              }}
              onClick={() => fileInputRef.current?.click()}
              className={`border-2 border-dashed rounded-xl p-7 text-center cursor-pointer transition-all ${
                isDragging
                  ? "border-[#F05A28] bg-[#FFF1EB]/50"
                  : file
                  ? "border-emerald-500 bg-emerald-50/40"
                  : "border-[#E5E7EB] hover:border-[#F05A28]/50 bg-[#F7F8FA]"
              }`}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf"
                className="hidden"
                onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
              />
              {file ? (
                <div>
                  <span className="material-symbols-outlined text-emerald-600 text-[28px] mb-1">check_circle</span>
                  <p className="text-sm font-semibold text-[#171717]">{file.name}</p>
                  <p className="text-xs text-[#646873] font-mono mt-0.5">
                    {(file.size / (1024 * 1024)).toFixed(2)} MB
                  </p>
                </div>
              ) : (
                <div>
                  <span className="material-symbols-outlined text-[#F05A28] text-[30px] mb-1">cloud_upload</span>
                  <p className="text-sm font-semibold text-[#171717]">Drop PDF here or click to browse</p>
                  <p className="text-xs text-[#9CA3AF] mt-1">PDF up to 50 MB • SHA-256 deduplicated</p>
                </div>
              )}
            </div>
          ) : (
            <div>
              <label className="block text-xs font-semibold text-[#171717] mb-1.5">arXiv ID / URL or DOI</label>
              <input
                type="text"
                required
                value={sourceInput}
                onChange={(e) => setSourceInput(e.target.value)}
                placeholder="e.g. 1706.03762 or https://arxiv.org/abs/2401.00001"
                className="w-full px-3.5 py-2.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#F05A28]/25 focus:border-[#F05A28]"
              />
            </div>
          )}

          {/* Manual Paper Bank Folder Picker */}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="text-xs font-semibold text-[#171717]">Paper Bank Folder (Manual)</label>
              <span className="text-[11px] text-[#2585F4]">No auto-sorting</span>
            </div>
            <select
              value={selectedFolderId}
              onChange={(e) => setSelectedFolderId(e.target.value)}
              className="w-full px-3.5 py-2.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-sm text-[#171717] focus:bg-white focus:outline-none focus:border-[#2585F4]"
            >
              <option value="">Unfiled (organize manually later)</option>
              {yearOptions.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-full border border-[#E5E7EB] text-xs font-semibold text-[#646873] hover:text-[#171717] cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || (mode === "upload" ? !file : !sourceInput.trim())}
              className="btn-primary px-6 py-2 text-xs flex items-center gap-1.5 cursor-pointer"
            >
              <span>{submitting ? "Uploading..." : "Analyze Paper"}</span>
              <span className="material-symbols-outlined text-[16px]">arrow_outward</span>
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
