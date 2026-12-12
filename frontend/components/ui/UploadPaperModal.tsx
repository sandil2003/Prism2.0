"use client";

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, bankApi, type DuplicatePaperDetail, type FolderTreeResponse } from "@/lib/api";
import { usePaperContext } from "@/lib/context/PaperContext";
import PrismIcon from "@/components/ui/PrismIcon";

interface UploadPaperModalProps {
  isOpen: boolean;
  onClose: () => void;
  defaultFolderId?: string | null;
}

export default function UploadPaperModal({
  isOpen,
  onClose,
  defaultFolderId = null,
}: UploadPaperModalProps) {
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

  useEffect(() => {
    if (!isOpen) return;
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape" && !submitting) {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, submitting, onClose]);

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
    if (picked.size > 50 * 1024 * 1024) {
      setError("PDF file exceeds the 50 MB size limit.");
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
      let createdPaperId: string;
      if (mode === "upload") {
        if (!file) return;
        const job = await uploadPaper(file, folderArg);
        createdPaperId = job.paper_id;
      } else {
        if (!sourceInput.trim()) return;
        const job = await importPaper(sourceInput.trim(), folderArg);
        createdPaperId = job.paper_id;
      }
      setFile(null);
      setSourceInput("");
      onClose();
      router.push(`/papers/${createdPaperId}/summary`);
    } catch (err: unknown) {
      if (
        err instanceof ApiError &&
        err.status === 409 &&
        err.detail &&
        typeof err.detail === "object"
      ) {
        setDuplicate(err.detail as DuplicatePaperDetail);
      } else {
        setError(err instanceof Error ? err.message : "Failed to process paper.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      data-testid="upload-modal"
      onClick={(e) => {
        if (e.target === e.currentTarget && !submitting) {
          onClose();
        }
      }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#161B26]/45 backdrop-blur-xs p-4 font-sans"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="upload-modal-title"
        className="bg-white rounded-[28px] border border-[#E8E6DF] shadow-2xl max-w-lg w-full max-h-[90vh] overflow-y-auto p-7 md:p-8 relative"
      >
        <div className="absolute top-0 inset-x-0 h-[3px] prism-hairline" />

        <div className="flex justify-between items-start mb-6 pt-1">
          <div>
            <h3 id="upload-modal-title" className="font-editorial text-2xl font-semibold text-[#161B26]">
              Add Research Paper
            </h3>
            <p className="text-[14px] text-[#4A5468] mt-1">
              Unfold a PDF or preprint into your 4–5 section comprehension guide.
            </p>
          </div>
          <button
            type="button"
            disabled={submitting}
            aria-label="Close modal"
            onClick={onClose}
            className="text-[#6E788C] hover:text-[#161B26] p-1.5 rounded-xl hover:bg-[#FAF9F6] cursor-pointer disabled:opacity-50"
          >
            <PrismIcon name="close" size={22} />
          </button>
        </div>

        {/* Mode Toggle */}
        <div className="grid grid-cols-2 gap-1.5 p-1.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl mb-6">
          <button
            type="button"
            onClick={() => {
              setMode("upload");
              setError(null);
              setDuplicate(null);
            }}
            className={`min-h-[40px] py-2 text-[14px] font-semibold rounded-xl transition-colors cursor-pointer ${
              mode === "upload" ? "bg-white text-[#161B26] shadow-2xs" : "text-[#4A5468]"
            }`}
          >
            Upload PDF
          </button>
          <button
            type="button"
            onClick={() => {
              setMode("import");
              setError(null);
              setDuplicate(null);
            }}
            className={`min-h-[40px] py-2 text-[14px] font-semibold rounded-xl transition-colors cursor-pointer ${
              mode === "import" ? "bg-white text-[#161B26] shadow-2xs" : "text-[#4A5468]"
            }`}
          >
            Import arXiv / DOI
          </button>
        </div>

        {error && (
          <div
            data-testid="upload-error"
            role="alert"
            className="mb-5 p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[13px] text-[#931338] flex items-center gap-2.5"
          >
            <PrismIcon name="error" size={18} className="text-[#BF1E4B]" />
            <span>{error}</span>
          </div>
        )}

        {duplicate && (
          <div data-testid="upload-duplicate-banner" className="mb-5 p-4 rounded-2xl bg-[#FEF9E7] border border-[#F6DF98] text-[13px]">
            <p className="font-semibold text-[#161B26] mb-1">Duplicate PDF Detected</p>
            <p className="text-[#4A5468] mb-3">
              &ldquo;{duplicate.existing_title}&rdquo; is already in your Paper Bank.
            </p>
            <button
              type="button"
              onClick={() => {
                selectPaper(duplicate.existing_paper_id);
                onClose();
                router.push(`/papers/${duplicate.existing_paper_id}/summary`);
              }}
              className="min-h-[38px] px-4 py-1.5 rounded-full bg-[#D89617] text-white font-semibold cursor-pointer"
            >
              Open Existing Paper
            </button>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-5">
          {mode === "upload" ? (
            <div
              role="button"
              tabIndex={0}
              aria-label="Drop PDF here or click to browse"
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setIsDragging(false);
                if (e.dataTransfer.files?.[0]) handleFile(e.dataTransfer.files[0]);
              }}
              onClick={() => fileInputRef.current?.click()}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault();
                  fileInputRef.current?.click();
                }
              }}
              className={`border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#BF1E4B]/40 ${
                isDragging
                  ? "border-[#BF1E4B] bg-[#FDF1F5]/70"
                  : file
                  ? "border-[#1EB36E] bg-[#EDFBF3]/70"
                  : "border-[#E8E6DF] hover:border-[#BF1E4B]/50 bg-[#FAF9F6]"
              }`}
            >
              <input
                data-testid="upload-file-input"
                ref={fileInputRef}
                type="file"
                accept=".pdf"
                className="hidden"
                onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
              />
              {file ? (
                <div>
                  <PrismIcon name="check_circle" size={32} className="text-[#0F7E4A] mb-1.5" />
                  <p className="text-[15px] font-semibold text-[#161B26] break-all">{file.name}</p>
                  <p className="text-[13px] text-[#4A5468] font-mono mt-1">
                    {(file.size / (1024 * 1024)).toFixed(2)} MB
                  </p>
                </div>
              ) : (
                <div>
                  <PrismIcon name="cloud_upload" size={34} className="text-[#BF1E4B] mb-2" />
                  <p className="text-[15px] font-semibold text-[#161B26]">
                    Drop PDF here or click to browse
                  </p>
                  <p className="text-[13px] text-[#4A5468] mt-1">
                    PDF up to 50 MB • SHA-256 deduplicated
                  </p>
                </div>
              )}
            </div>
          ) : (
            <div>
              <label
                htmlFor="upload-source-input"
                className="block text-[14px] font-semibold text-[#161B26] mb-2"
              >
                arXiv ID / URL or DOI
              </label>
              <input
                id="upload-source-input"
                type="text"
                required
                value={sourceInput}
                onChange={(e) => setSourceInput(e.target.value)}
                placeholder="e.g. 1706.03762 or https://arxiv.org/abs/2401.00001"
                className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#248FAD]/25 focus:border-[#248FAD]"
              />
            </div>
          )}

          {/* Manual Paper Bank Folder Picker */}
          <div>
            <div className="flex items-center justify-between mb-2">
              <label
                htmlFor="upload-folder-select"
                className="text-[14px] font-semibold text-[#161B26]"
              >
                Paper Bank Folder
              </label>
              <span className="text-[13px] font-medium text-[#14667D]">Manual placement</span>
            </div>
            <select
              id="upload-folder-select"
              data-testid="upload-folder-select"
              value={selectedFolderId}
              onChange={(e) => setSelectedFolderId(e.target.value)}
              className="w-full min-h-[46px] px-4 py-2.5 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[15px] text-[#161B26] focus:bg-white focus:outline-none focus:border-[#248FAD]"
            >
              <option value="">Unfiled (organize manually later)</option>
              {yearOptions.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <button
              type="button"
              disabled={submitting}
              onClick={onClose}
              className="btn-prism-ghost min-h-[44px] px-5 py-2 text-[14px] cursor-pointer disabled:opacity-50"
            >
              Cancel
            </button>
            <button
              data-testid="upload-submit"
              type="submit"
              disabled={submitting || (mode === "upload" ? !file : !sourceInput.trim())}
              className="btn-prism min-h-[44px] px-6 py-2 text-[14px] flex items-center gap-2 cursor-pointer"
            >
              <span>{submitting ? "Uploading..." : "Analyze Paper"}</span>
              <PrismIcon name="arrow_outward" size={17} />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
