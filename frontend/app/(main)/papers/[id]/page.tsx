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
    return (
      <div className="max-w-4xl mx-auto px-6 py-14 text-[15px] text-[#4A5468]">
        Loading paper...
      </div>
    );
  }

  if (!paper) {
    return (
      <div className="max-w-3xl mx-auto px-6 py-24 text-center">
        <h2 className="font-editorial text-3xl font-semibold text-[#161B26] mb-3">
          Paper Not Found
        </h2>
        <Link
          href="/bank"
          className="btn-prism min-h-[44px] text-[14px] px-6 py-2.5 inline-flex items-center mt-4"
        >
          Return to Paper Bank
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto px-6 sm:px-10 py-10 md:py-12 font-sans">
      <div className="bg-white border border-[#E8E6DF] rounded-[30px] p-7 md:p-10">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
          <div className="flex items-center gap-2 text-[13px] text-[#4A5468] font-mono">
            {paper.venue && <span>{paper.venue} ·</span>}
            {paper.publication_year && <span>{paper.publication_year} ·</span>}
            <span>{paper.page_count} pages</span>
          </div>

          <Link
            href="/bank"
            className="text-[14px] font-semibold text-[#4A5468] hover:text-[#161B26]"
          >
            ← Back to Paper Bank
          </Link>
        </div>

        <h1 className="font-editorial text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15] mb-3">
          {paper.title}
        </h1>
        <p className="text-[15px] text-[#4A5468] mb-7">
          {paper.authors?.join(", ") || "Unknown Authors"}
        </p>

        {paper.abstract && (
          <div className="p-6 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF] mb-7">
            <p className="text-[13px] font-semibold text-[#6E788C] mb-2">Abstract</p>
            <p className="text-[15px] text-[#353D4F] leading-[1.7]">{paper.abstract}</p>
          </div>
        )}

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={() => {
              selectPaper(paper.id);
              router.push("/summary");
            }}
            className="btn-prism min-h-[44px] px-6 py-2.5 text-[14px] flex items-center gap-2 cursor-pointer"
          >
            <span className="material-symbols-outlined text-[18px]">auto_awesome</span>
            <span>Open 4–5 Section Comprehension Doc</span>
          </button>

          <button
            type="button"
            onClick={() => setNotesOpen(true)}
            className="btn-prism-ghost min-h-[44px] px-5 py-2.5 text-[14px] flex items-center gap-2 cursor-pointer"
          >
            <span className="material-symbols-outlined text-[18px] text-[#D89617]">edit_note</span>
            <span>Structured Notes</span>
          </button>

          <button
            type="button"
            onClick={() => {
              selectPaper(paper.id);
              router.push("/intuition");
            }}
            className="min-h-[44px] px-5 py-2.5 rounded-full bg-[#EDFBF3] border border-[#B6EBD0] text-[14px] font-semibold text-[#0A5C36] hover:bg-[#DCF7E8] transition-colors cursor-pointer"
          >
            Math Intuition
          </button>
        </div>
      </div>

      <NotesDrawer paperId={paper.id} isOpen={notesOpen} onClose={() => setNotesOpen(false)} />
    </div>
  );
}
