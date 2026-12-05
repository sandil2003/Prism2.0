"use client";

import { useState } from "react";
import type { Paper, ProjectCollection } from "@/lib/api";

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

  if (!isOpen) return null;

  const available = bankPapers.filter((p) => {
    if (linkedPaperIds.has(p.id)) return false;
    if (!query.trim()) return true;
    return p.title.toLowerCase().includes(query.toLowerCase());
  });

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-xs p-4 font-sans">
      <div className="bg-white rounded-2xl border border-[#E5E7EB] shadow-xl max-w-lg w-full p-6">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-base font-bold text-[#171717]">Link Paper from Bank</h3>
            <p className="text-xs text-[#646873]">
              Reference-based (Zotero model): links papers without duplicating PDFs or analyses.
            </p>
          </div>
          <button type="button" onClick={onClose} className="text-[#9CA3AF] hover:text-[#171717] cursor-pointer">
            <span className="material-symbols-outlined text-[20px]">close</span>
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 mb-4">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search your Paper Bank..."
            className="px-3 py-2 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs"
          />
          <select
            value={collectionId}
            onChange={(e) => setCollectionId(e.target.value)}
            className="px-3 py-2 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs"
          >
            <option value="">Project Root (No Sub-collection)</option>
            {collections.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>

        <div className="max-h-72 overflow-y-auto divide-y divide-[#E5E7EB] border border-[#E5E7EB] rounded-xl">
          {available.length === 0 ? (
            <p className="p-6 text-center text-xs text-[#646873]">No unlinked matching papers in your Bank.</p>
          ) : (
            available.map((p) => (
              <div key={p.id} className="p-3 flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-[#171717] truncate">{p.title}</p>
                  <p className="text-[11px] text-[#9CA3AF] truncate">
                    {p.authors?.join(", ") || "Unknown Authors"}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={busyId === p.id}
                  onClick={async () => {
                    setBusyId(p.id);
                    try {
                      await onLink(p.id, collectionId || null);
                    } finally {
                      setBusyId(null);
                    }
                  }}
                  className="px-3 py-1 rounded-full bg-[#F05A28] text-white text-xs font-semibold hover:bg-[#D94B1C] shrink-0 cursor-pointer"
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
