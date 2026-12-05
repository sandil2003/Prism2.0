"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  bankApi,
  type FolderDeleteImpact,
  type FolderTreeResponse,
  type Paper,
  type TopicFolderTreeItem,
} from "@/lib/api";
import { usePaperContext } from "@/lib/context/PaperContext";
import SafeDeleteFolderModal from "@/components/bank/SafeDeleteFolderModal";
import UploadPaperModal from "@/components/ui/UploadPaperModal";

export default function PaperBankPage() {
  const router = useRouter();
  const { selectPaper, movePaper, deletePaper } = usePaperContext();

  const [tree, setTree] = useState<FolderTreeResponse>({ topics: [], unfiled_count: 0 });
  const [selectedTopicId, setSelectedTopicId] = useState<string | null>(null);
  const [selectedYearId, setSelectedYearId] = useState<string | null>(null);
  const [viewingUnfiled, setViewingUnfiled] = useState(false);

  const [papers, setPapers] = useState<Paper[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [newTopicName, setNewTopicName] = useState("");
  const [newYearName, setNewYearName] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [uploadOpen, setUploadOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<{ id: string; name: string; impact: FolderDeleteImpact } | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);

  const loadTree = useCallback(async () => {
    try {
      const data = await bankApi.getFolderTree();
      setTree(data);
      return data;
    } catch {
      return null;
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadTree().then((data) => {
        if (data && data.topics.length > 0) {
          const firstTopic = data.topics[0];
          setSelectedTopicId(firstTopic.id);
          if (firstTopic.years.length > 0) {
            setSelectedYearId(firstTopic.years[0].id);
          }
        } else {
          setViewingUnfiled(true);
        }
      });
    }, 0);
    return () => clearTimeout(timer);
  }, [loadTree]);

  const loadPapers = useCallback(async () => {
    try {
      if (viewingUnfiled) {
        setPapers(await bankApi.getUnfiledPapers(searchQuery || undefined));
      } else if (selectedYearId) {
        setPapers(await bankApi.getFolderPapers(selectedYearId, searchQuery || undefined));
      } else {
        setPapers([]);
      }
    } catch {
      setPapers([]);
    }
  }, [selectedYearId, viewingUnfiled, searchQuery]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadPapers();
    }, 0);
    return () => clearTimeout(timer);
  }, [loadPapers]);

  const activeTopic: TopicFolderTreeItem | undefined = tree.topics.find((t) => t.id === selectedTopicId);
  const activeYear = activeTopic?.years.find((y) => y.id === selectedYearId);

  const allYearOptions = tree.topics.flatMap((t) =>
    t.years.map((y) => ({ id: y.id, label: `${t.name} / ${y.name}` }))
  );

  const handleCreateTopic = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTopicName.trim()) return;
    setErrorMsg(null);
    try {
      const created = await bankApi.createFolder({ name: newTopicName.trim(), folder_type: "TOPIC" });
      setNewTopicName("");
      await loadTree();
      setSelectedTopicId(created.id);
      setSelectedYearId(null);
      setViewingUnfiled(false);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Could not create Topic folder.");
    }
  };

  const handleCreateYear = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTopicId || !newYearName.trim()) return;
    setErrorMsg(null);
    try {
      const created = await bankApi.createFolder({
        name: newYearName.trim(),
        folder_type: "YEAR",
        parent_id: selectedTopicId,
      });
      setNewYearName("");
      await loadTree();
      setSelectedYearId(created.id);
      setViewingUnfiled(false);
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Year must be a 4-digit year (1900–2100).");
    }
  };

  const handleRequestDeleteFolder = async (folderId: string, name: string) => {
    setErrorMsg(null);
    const impact = await bankApi.deleteFolder(folderId, "check");
    if (impact.deleted) {
      if (selectedYearId === folderId) setSelectedYearId(null);
      if (selectedTopicId === folderId) {
        setSelectedTopicId(null);
        setSelectedYearId(null);
      }
      await loadTree();
      await loadPapers();
    } else {
      setDeleteTarget({ id: folderId, name, impact });
    }
  };

  const handleConfirmDelete = async (mode: "move_to_unfiled" | "delete_papers") => {
    if (!deleteTarget) return;
    setDeleteBusy(true);
    try {
      await bankApi.deleteFolder(deleteTarget.id, mode);
      if (selectedYearId === deleteTarget.id) setSelectedYearId(null);
      if (selectedTopicId === deleteTarget.id) {
        setSelectedTopicId(null);
        setSelectedYearId(null);
      }
      setDeleteTarget(null);
      await loadTree();
      await loadPapers();
    } finally {
      setDeleteBusy(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-6 md:px-10 py-8 font-sans">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-[#171717]">Paper Bank</h1>
          <p className="text-xs text-[#646873] mt-1">Organize papers in your own Topic → Year folders.</p>
        </div>

        <button
          type="button"
          onClick={() => setUploadOpen(true)}
          className="btn-primary px-5 py-2.5 text-xs flex items-center gap-1.5 cursor-pointer"
        >
          <span className="material-symbols-outlined text-[17px]">upload_file</span>
          <span>Upload to Folder</span>
          <span className="material-symbols-outlined text-[15px]">arrow_outward</span>
        </button>
      </div>

      {errorMsg && (
        <div className="mb-5 p-3 rounded-xl bg-[#FFF1EB] border border-[#F05A28]/30 text-xs text-[#171717] flex items-center justify-between">
          <span>{errorMsg}</span>
          <button type="button" onClick={() => setErrorMsg(null)} className="text-[#F05A28] font-bold">✕</button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Column 1: Topic Folders + Unfiled */}
        <div className="lg:col-span-4 bg-white border border-[#E5E7EB] rounded-2xl p-5 flex flex-col">
          <h2 className="text-xs font-bold uppercase tracking-wider text-[#9CA3AF] mb-3">
            1. Topics (Created by You)
          </h2>

          <form onSubmit={handleCreateTopic} className="flex gap-2 mb-4">
            <input
              type="text"
              value={newTopicName}
              onChange={(e) => setNewTopicName(e.target.value)}
              placeholder="e.g. Computer Vision"
              className="flex-1 px-3 py-2 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs focus:bg-white focus:outline-none focus:border-[#F05A28]"
            />
            <button
              type="submit"
              className="px-3.5 py-2 rounded-xl bg-[#171717] text-white text-xs font-semibold hover:bg-[#333333] cursor-pointer"
            >
              + Topic
            </button>
          </form>

          <div className="space-y-1.5 flex-1">
            {tree.topics.map((topic) => {
              const active = !viewingUnfiled && selectedTopicId === topic.id;
              return (
                <div
                  key={topic.id}
                  className={`flex items-center justify-between px-3 py-2.5 rounded-xl border transition-colors ${
                    active ? "bg-[#FFF1EB] border-[#F05A28]/30" : "border-transparent hover:bg-[#F7F8FA]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => {
                      setViewingUnfiled(false);
                      setSelectedTopicId(topic.id);
                      setSelectedYearId(topic.years[0]?.id || null);
                    }}
                    className="flex items-center gap-2 text-left flex-1 cursor-pointer"
                  >
                    <span className={`material-symbols-outlined text-[18px] ${active ? "text-[#F05A28]" : "text-[#646873]"}`}>
                      folder
                    </span>
                    <span className="text-xs font-semibold text-[#171717] truncate">{topic.name}</span>
                  </button>
                  <div className="flex items-center gap-1.5">
                    <span className="text-[11px] font-mono text-[#646873] bg-[#F7F8FA] px-2 py-0.5 rounded-full">
                      {topic.paper_count}
                    </span>
                    <button
                      type="button"
                      title="Delete Topic"
                      onClick={() => handleRequestDeleteFolder(topic.id, topic.name)}
                      className="text-[#9CA3AF] hover:text-[#F05A28] p-0.5 cursor-pointer"
                    >
                      <span className="material-symbols-outlined text-[16px]">delete</span>
                    </button>
                  </div>
                </div>
              );
            })}

            <button
              type="button"
              onClick={() => setViewingUnfiled(true)}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl border mt-3 cursor-pointer ${
                viewingUnfiled ? "bg-[#FFF1EB] border-[#F05A28]/30" : "border-transparent hover:bg-[#F7F8FA]"
              }`}
            >
              <span className="flex items-center gap-2 text-xs font-semibold text-[#171717]">
                <span className="material-symbols-outlined text-[18px] text-[#F05A28]">inbox</span>
                <span>Unfiled Papers</span>
              </span>
              <span className="text-[11px] font-mono text-[#F05A28] bg-white px-2 py-0.5 rounded-full border border-[#E5E7EB]">
                {tree.unfiled_count}
              </span>
            </button>
          </div>
        </div>

        {/* Column 2 & 3: Year Subfolders + Papers List */}
        <div className="lg:col-span-8 space-y-5">
          {!viewingUnfiled && activeTopic && (
            <div className="bg-white border border-[#E5E7EB] rounded-2xl p-5">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div>
                  <h2 className="text-xs font-bold uppercase tracking-wider text-[#9CA3AF]">
                    2. Year Subfolders in {activeTopic.name}
                  </h2>
                </div>
                <form onSubmit={handleCreateYear} className="flex gap-2">
                  <input
                    type="text"
                    value={newYearName}
                    onChange={(e) => setNewYearName(e.target.value)}
                    placeholder="2026"
                    maxLength={4}
                    className="w-24 px-3 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs font-mono focus:bg-white focus:outline-none focus:border-[#F05A28]"
                  />
                  <button
                    type="submit"
                    className="px-3.5 py-1.5 rounded-xl bg-[#171717] text-white text-xs font-semibold hover:bg-[#333] cursor-pointer"
                  >
                    + Year
                  </button>
                </form>
              </div>

              {activeTopic.years.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {activeTopic.years.map((yr) => {
                    const active = selectedYearId === yr.id;
                    return (
                      <div
                        key={yr.id}
                        className={`inline-flex items-center gap-2 pl-3.5 pr-2 py-1.5 rounded-full border text-xs font-semibold transition-all ${
                          active
                            ? "bg-[#F05A28] text-white border-[#F05A28]"
                            : "bg-[#F7F8FA] text-[#171717] border-[#E5E7EB] hover:border-[#F05A28]/40"
                        }`}
                      >
                        <button
                          type="button"
                          onClick={() => setSelectedYearId(yr.id)}
                          className="flex items-center gap-1.5 cursor-pointer"
                        >
                          <span className="font-mono">{yr.name}</span>
                          <span className={`text-[10px] px-1.5 py-0.2 rounded-full ${active ? "bg-white/20" : "bg-white text-[#646873]"}`}>
                            {yr.paper_count}
                          </span>
                        </button>
                        <button
                          type="button"
                          onClick={() => handleRequestDeleteFolder(yr.id, `${activeTopic.name} / ${yr.name}`)}
                          className={`p-0.5 rounded-full cursor-pointer ${active ? "hover:bg-white/20" : "text-[#9CA3AF] hover:text-[#F05A28]"}`}
                        >
                          <span className="material-symbols-outlined text-[14px]">close</span>
                        </button>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p className="text-xs text-[#646873]">
                  No year subfolders yet. Create one (e.g., <code className="font-mono">2026</code>) to organize papers under {activeTopic.name}.
                </p>
              )}
            </div>
          )}

          {/* Papers List Card */}
          <div className="bg-white border border-[#E5E7EB] rounded-2xl p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <h2 className="text-sm font-bold text-[#171717]">
                {viewingUnfiled
                  ? "Unfiled Papers"
                  : activeTopic && activeYear
                  ? `${activeTopic.name} / ${activeYear.name}`
                  : "Select a Year Subfolder"}
              </h2>
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter papers..."
                className="px-3 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs focus:bg-white focus:outline-none focus:border-[#F05A28]"
              />
            </div>

            {papers.length === 0 ? (
              <div className="py-12 text-center border border-dashed border-[#E5E7EB] rounded-xl bg-[#F7F8FA]/60">
                <p className="text-sm font-semibold text-[#171717] mb-1">No papers in this folder yet</p>
                <p className="text-xs text-[#646873] mb-4">
                  Upload a PDF directly here or move an existing paper manually.
                </p>
                <button
                  type="button"
                  onClick={() => setUploadOpen(true)}
                  className="btn-primary px-5 py-2 text-xs cursor-pointer"
                >
                  Upload Paper Here
                </button>
              </div>
            ) : (
              <div className="divide-y divide-[#E5E7EB]">
                {papers.map((paper) => (
                  <div key={paper.id} className="py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div className="min-w-0">
                      <button
                        type="button"
                        onClick={() => {
                          selectPaper(paper.id);
                          router.push("/summary");
                        }}
                        className="text-sm font-bold text-[#171717] hover:text-[#F05A28] text-left truncate block cursor-pointer"
                      >
                        {paper.title}
                      </button>
                      <p className="text-xs text-[#646873] mt-0.5 truncate">
                        {paper.authors?.join(", ") || "Unknown Authors"} • {paper.page_count} pages
                      </p>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <select
                        aria-label="Move to folder"
                        value={paper.folder_id || ""}
                        onChange={async (e) => {
                          await movePaper(paper.id, e.target.value || null);
                          await loadTree();
                          await loadPapers();
                        }}
                        className="px-2.5 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-lg text-[11px] text-[#171717]"
                      >
                        <option value="">Unfiled</option>
                        {allYearOptions.map((opt) => (
                          <option key={opt.id} value={opt.id}>
                            {opt.label}
                          </option>
                        ))}
                      </select>

                      <button
                        type="button"
                        onClick={() => {
                          selectPaper(paper.id);
                          router.push("/summary");
                        }}
                        className="px-3 py-1.5 rounded-full bg-[#FFF1EB] text-[#F05A28] text-xs font-semibold hover:bg-[#ffe3d6] cursor-pointer"
                      >
                        Read 4–5 Doc
                      </button>

                      <button
                        type="button"
                        title="Delete Paper"
                        onClick={async () => {
                          await deletePaper(paper.id);
                          await loadTree();
                          await loadPapers();
                        }}
                        className="p-1.5 text-[#9CA3AF] hover:text-[#F05A28] cursor-pointer"
                      >
                        <span className="material-symbols-outlined text-[18px]">delete</span>
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      <UploadPaperModal
        isOpen={uploadOpen}
        onClose={() => {
          setUploadOpen(false);
          loadTree();
          loadPapers();
        }}
        defaultFolderId={!viewingUnfiled ? selectedYearId : null}
      />

      <SafeDeleteFolderModal
        folderName={deleteTarget?.name || ""}
        impact={deleteTarget?.impact || null}
        busy={deleteBusy}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
    </div>
  );
}
