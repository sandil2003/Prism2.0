"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { fetchPaperById, type Paper } from "@/lib/api";
import { usePaperContext } from "@/lib/context/PaperContext";
import NotesDrawer from "@/components/notes/NotesDrawer";

export default function PaperDetails() {
  const params = useParams();
  const router = useRouter();
  const id = params?.id as string;
  const { selectPaper, selectedPaperId, papers } = usePaperContext();
  const [paper, setPaper] = useState<Paper | null>(null);
  const [loading, setLoading] = useState(true);
  const [notesOpen, setNotesOpen] = useState(false);

  useEffect(() => {
    if (!id) return;
    let active = true;
    const timer = setTimeout(() => {
      if (!active) return;
      if (id !== selectedPaperId) selectPaper(id);
      const found = papers.find((p) => p.id === id);
      if (found) {
        setPaper(found);
        setLoading(false);
      } else {
        fetchPaperById(id).then((p) => {
          if (!active) return;
          setPaper(p);
          setLoading(false);
        });
      }
    }, 0);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [id, selectedPaperId, selectPaper, papers]);

  if (loading) {
    return <div className="max-w-4xl mx-auto px-6 py-12 text-sm text-[#646873]">Loading paper...</div>;
  }

  if (!paper) {
    return (
      <div className="max-w-3xl mx-auto px-6 py-20 text-center">
        <h2 className="text-2xl font-bold text-[#171717] mb-2">Paper Not Found</h2>
        <Link href="/bank" className="btn-primary text-xs px-5 py-2 inline-block mt-4">
          Return to Paper Bank
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-6 md:px-10 py-10 font-sans">
      <div className="bg-white border border-[#E5E7EB] rounded-2xl p-7">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2 text-xs text-[#646873] font-mono">
            {paper.venue && <span>{paper.venue} ·</span>}
            {paper.publication_year && <span>{paper.publication_year} ·</span>}
            <span>{paper.page_count} pages</span>
          </div>

          <Link href="/bank" className="text-xs font-semibold text-[#646873] hover:text-[#171717]">
            ← Back to Paper Bank
          </Link>
        </div>

        <h1 className="text-2xl md:text-3xl font-bold text-[#171717] mb-2">{paper.title}</h1>
        <p className="text-sm text-[#646873] mb-6">{paper.authors?.join(", ") || "Unknown Authors"}</p>

        {paper.abstract && (
          <div className="p-4 rounded-xl bg-[#F7F8FA] border border-[#E5E7EB] mb-6">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#9CA3AF] mb-1">Abstract</p>
            <p className="text-xs text-[#646873] leading-relaxed">{paper.abstract}</p>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => {
              selectPaper(paper.id);
              router.push("/summary");
            }}
            className="btn-primary px-5 py-2.5 text-xs flex items-center gap-1.5 cursor-pointer"
          >
            <span className="material-symbols-outlined text-[16px]">auto_awesome</span>
            <span>Open 4–5 Section Comprehension Doc</span>
          </button>

          <button
            type="button"
            onClick={() => setNotesOpen(true)}
            className="px-4 py-2.5 rounded-full bg-white border border-[#E5E7EB] text-[#171717] text-xs font-semibold hover:bg-[#F7F8FA] flex items-center gap-1.5 cursor-pointer"
          >
            <span className="material-symbols-outlined text-[16px]">edit_note</span>
            <span>Structured Notes</span>
          </button>

          <button
            type="button"
            onClick={() => {
              selectPaper(paper.id);
              router.push("/intuition");
            }}
            className="px-4 py-2.5 rounded-full bg-white border border-[#E5E7EB] text-xs font-semibold text-[#171717] hover:bg-[#F7F8FA] cursor-pointer"
          >
            Math Intuition
          </button>
        </div>
      </div>

      <NotesDrawer paperId={paper.id} isOpen={notesOpen} onClose={() => setNotesOpen(false)} />
    </div>
  );
}
