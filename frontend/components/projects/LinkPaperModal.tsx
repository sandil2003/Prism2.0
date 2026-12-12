"use client";

import { useEffect, useState } from "react";
import type { Paper, ProjectCollection } from "@/lib/api";
import PrismIcon from "@/components/ui/PrismIcon";

interface LinkPaperModalProps {
  isOpen: boolean;
  onClose: () => void;
  bankPapers: Paper[];
  linkedPaperIds: Set<string>;
  collections: ProjectCollection[];
  onLink: (paperId: string, collectionId: string | null) => Promise<void>;
}

export default function LinkPaperModal({
  isOpen,
  onClose,
  bankPapers,
  linkedPaperIds,
  collections,
  onLink,
}: LinkPaperModalProps) {
  const [query, setQuery] = useState("");
  const [collectionId, setCollectionId] = useState<string>("");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!isOpen) return;
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape" && !busyId) {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, busyId, onClose]);

  if (!isOpen) return null;

  const available = bankPapers.filter((p) => {
    if (linkedPaperIds.has(p.id)) return false;
    if (!query.trim()) return true;
    return p.title.toLowerCase().includes(query.toLowerCase());
  });

  return (
    <div
      data-testid="link-paper-modal"
      onClick={(e) => {
        if (e.target === e.currentTarget && !busyId) {
          onClose();
        }
      }}
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#161B26]/45 backdrop-blur-xs p-4 font-sans"
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="link-paper-modal-title"
        className="bg-white rounded-[28px] border border-[#E8E6DF] shadow-2xl max-w-lg w-full max-h-[90vh] overflow-y-auto p-7"
      >
        <div className="flex items-start justify-between mb-5">
          <div>
            <h3 id="link-paper-modal-title" className="font-editorial text-xl font-semibold text-[#161B26]">
              Link Paper from Bank
            </h3>
            <p className="text-[14px] text-[#4A5468] mt-1">
              Links papers without duplicating PDFs or analyses.
            </p>
          </div>
          <button
            data-testid="link-paper-close-btn"
            aria-label="Close"
            type="button"
            disabled={Boolean(busyId)}
            onClick={onClose}
            className="text-[#6E788C] hover:text-[#161B26] p-1 cursor-pointer disabled:opacity-50"
          >
            <PrismIcon name="close" size={22} />
          </button>
        </div>

        {errorMsg && (
          <div
            role="alert"
            className="mb-4 p-3.5 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[13px] text-[#931338]"
          >
            {errorMsg}
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-5">
          <input
            type="text"
            aria-label="Search papers to link"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search your Paper Bank..."
            className="min-h-[42px] px-4 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px]"
          />
          <select
            aria-label="Target sub-collection"
            value={collectionId}
            onChange={(e) => setCollectionId(e.target.value)}
            className="min-h-[42px] px-4 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px]"
          >
            <option value="">Project Root (No Sub-collection)</option>
            {collections.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>

        <div className="max-h-72 overflow-y-auto divide-y divide-[#E8E6DF] border border-[#E8E6DF] rounded-2xl">
          {available.length === 0 ? (
            <p className="p-7 text-center text-[14px] text-[#4A5468]">
              No unlinked matching papers in your Bank.
            </p>
          ) : (
            available.map((p) => (
              <div key={p.id} className="p-4 flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-[14px] font-semibold text-[#161B26] truncate">{p.title}</p>
                  <p className="text-[13px] text-[#4A5468] truncate">
                    {p.authors?.join(", ") || "Unknown Authors"}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={busyId === p.id}
                  onClick={async () => {
                    setErrorMsg(null);
                    setBusyId(p.id);
                    try {
                      await onLink(p.id, collectionId || null);
                    } catch (err: unknown) {
                      setErrorMsg(err instanceof Error ? err.message : "Could not link paper.");
                    } finally {
                      setBusyId(null);
                    }
                  }}
                  className="min-h-[38px] px-4 py-1.5 rounded-full bg-[#248FAD] text-white text-[13px] font-semibold hover:bg-[#14667D] transition-colors shrink-0 cursor-pointer"
                >
                  {busyId === p.id ? "Linking..." : "+ Link"}
                </button>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
