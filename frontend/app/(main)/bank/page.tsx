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
import dynamic from "next/dynamic";
import PrismIcon from "@/components/ui/PrismIcon";
import PrismSelect from "@/components/ui/PrismSelect";

const SafeDeleteFolderModal = dynamic(() => import("@/components/bank/SafeDeleteFolderModal"), {
  ssr: false,
});
const UploadPaperModal = dynamic(() => import("@/components/ui/UploadPaperModal"), {
  ssr: false,
});

export default function PaperBankPage() {
  const router = useRouter();
  const { selectPaper, movePaper, deletePaper } = usePaperContext();

  const [tree, setTree] = useState<FolderTreeResponse>({ topics: [], unfiled_count: 0 });
  const [selectedTopicId, setSelectedTopicId] = useState<string | null>(null);
  const [selectedYearId, setSelectedYearId] = useState<string | null>(null);
  const [viewingUnfiled, setViewingUnfiled] = useState(false);

  const [papers, setPapers] = useState<Paper[]>([]);
  const [initialLoading, setInitialLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState("");
  const [newTopicName, setNewTopicName] = useState("");
  const [newYearName, setNewYearName] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [uploadOpen, setUploadOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<{
    id: string;
    name: string;
    impact: FolderDeleteImpact;
  } | null>(null);
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [confirmDeletePaperId, setConfirmDeletePaperId] = useState<string | null>(null);
  const [deletingPaperId, setDeletingPaperId] = useState<string | null>(null);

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
    let active = true;
    const timer = setTimeout(() => {
      void loadTree()
        .then((data) => {
          if (!active) return;
          if (data && data.topics.length > 0) {
            const firstTopic = data.topics[0];
            setSelectedTopicId(firstTopic.id);
            if (firstTopic.years.length > 0) {
              setSelectedYearId(firstTopic.years[0].id);
            }
          } else {
            setViewingUnfiled(true);
          }
        })
        .finally(() => {
          if (active) setInitialLoading(false);
        });
    }, 0);
    return () => {
      active = false;
      clearTimeout(timer);
    };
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

  const activeTopic: TopicFolderTreeItem | undefined = tree.topics.find(
    (t) => t.id === selectedTopicId
  );
  const activeYear = activeTopic?.years.find((y) => y.id === selectedYearId);

  const allYearOptions = tree.topics.flatMap((t) =>
    t.years.map((y) => ({ id: y.id, label: `${t.name} / ${y.name}` }))
  );

  const handleCreateTopic = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTopicName.trim()) return;
    setErrorMsg(null);
    try {
      const created = await bankApi.createFolder({
        name: newTopicName.trim(),
        folder_type: "TOPIC",
      });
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
      setErrorMsg(
        err instanceof Error ? err.message : "Year must be a 4-digit year (1900–2100)."
      );
    }
  };

  const handleRequestDeleteFolder = async (folderId: string, name: string) => {
    setErrorMsg(null);
    try {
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
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Could not check folder deletion impact.");
    }
  };

  const handleConfirmDelete = async (mode: "move_to_unfiled" | "delete_papers") => {
    if (!deleteTarget) return;
    setDeleteBusy(true);
    setErrorMsg(null);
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
    } catch (err: unknown) {
      setErrorMsg(err instanceof Error ? err.message : "Could not delete folder.");
    } finally {
      setDeleteBusy(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-10 lg:px-12 py-6 md:py-12 font-sans space-y-6 md:space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4 sm:gap-5">
        <div>
          <h1 className="font-editorial text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15]">
            Paper Bank
          </h1>
          <p className="text-[15px] text-[#4A5468] mt-1.5">
            Arrange every paper cleanly inside your own Topic and Year folders.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setUploadOpen(true)}
          className="btn-prism min-h-[46px] px-6 py-2.5 text-[14px] flex items-center gap-2 cursor-pointer"
        >
          <PrismIcon name="upload_file" size={19} />
          <span>Upload to Folder</span>
          <PrismIcon name="arrow_outward" size={16} />
        </button>
      </div>

      {errorMsg && (
        <div
          data-testid="bank-error"
          role="alert"
          className="p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[14px] text-[#931338] flex items-center justify-between"
        >
          <span>{errorMsg}</span>
          <button
            type="button"
            aria-label="Dismiss error"
            onClick={() => setErrorMsg(null)}
            className="text-[#BF1E4B] font-bold px-2 py-1 cursor-pointer"
          >
            ✕
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 sm:gap-7">
        {/* Column 1: Topic Folders + Unfiled */}
        <div className="lg:col-span-4 bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-4 sm:p-6 md:p-7 flex flex-col">
          <h2 className="font-editorial text-xl font-semibold text-[#161B26] mb-4">
            Your Topics
          </h2>

          <form onSubmit={handleCreateTopic} className="flex gap-2 sm:gap-2.5 mb-5">
            <input
              data-testid="bank-topic-input"
              aria-label="New topic folder name"
              type="text"
              value={newTopicName}
              onChange={(e) => setNewTopicName(e.target.value)}
              placeholder="e.g. Computer Vision"
              className="flex-1 min-w-0 min-h-[44px] px-3.5 sm:px-4 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] text-[#161B26] placeholder:text-[#596377] focus:bg-white focus:outline-none focus:border-[#BF1E4B]"
            />
            <button
              data-testid="bank-topic-submit"
              type="submit"
              className="min-h-[44px] px-4 py-2 rounded-2xl bg-[#161B26] text-white text-[13px] font-semibold hover:bg-[#BF1E4B] transition-colors cursor-pointer shrink-0"
            >
              + Topic
            </button>
          </form>

          <div className="space-y-2 flex-1">
            {tree.topics.map((topic) => {
              const active = !viewingUnfiled && selectedTopicId === topic.id;
              return (
                <div
                  key={topic.id}
                  className={`flex items-center justify-between px-4 py-3 rounded-2xl border transition-all ${
                    active
                      ? "bg-[#FDF1F5] border-[#F3C4D3]"
                      : "border-transparent hover:bg-[#FAF9F6]"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => {
                      setViewingUnfiled(false);
                      setSelectedTopicId(topic.id);
                      setSelectedYearId(topic.years[0]?.id || null);
                    }}
                    className="flex items-center gap-3 text-left flex-1 cursor-pointer min-w-0"
                  >
                    <PrismIcon name="folder" size={20} className={`shrink-0 ${ active ? "text-[#BF1E4B]" : "text-[#596377]" }`} />
                    <span className="text-[14px] font-semibold text-[#161B26] truncate">
                      {topic.name}
                    </span>
                  </button>
                  <div className="flex items-center gap-2 shrink-0">
                    <span className="text-[13px] font-mono text-[#4A5468] bg-white border border-[#E8E6DF] px-2.5 py-0.5 rounded-full">
                      {topic.paper_count}
                    </span>
                    <button
                      type="button"
                      title="Delete Topic"
                      aria-label={`Delete topic ${topic.name}`}
                      onClick={() => handleRequestDeleteFolder(topic.id, topic.name)}
                      className="text-[#596377] hover:text-[#BF1E4B] p-1 cursor-pointer"
                    >
                      <PrismIcon name="delete" size={18} />
                    </button>
                  </div>
                </div>
              );
            })}

            <button
              data-testid="bank-unfiled-btn"
              type="button"
              onClick={() => setViewingUnfiled(true)}
              className={`w-full flex items-center justify-between px-4 py-3 rounded-2xl border mt-4 cursor-pointer transition-colors ${
                viewingUnfiled
                  ? "bg-[#FDF1F5] border-[#F3C4D3]"
                  : "border-[#E8E6DF]/70 bg-[#FAF9F6]/60 hover:bg-[#FAF9F6]"
              }`}
            >
              <span className="flex items-center gap-3 text-[14px] font-semibold text-[#161B26]">
                <PrismIcon name="inbox" size={20} className="text-[#BF1E4B]" />
                <span>Unfiled Papers</span>
              </span>
              <span className="text-[13px] font-mono font-semibold text-[#931338] bg-white px-2.5 py-0.5 rounded-full border border-[#F3C4D3]">
                {tree.unfiled_count}
              </span>
            </button>
          </div>
        </div>

        {/* Column 2: Year Subfolders + Papers List */}
        <div className="lg:col-span-8 space-y-5 sm:space-y-6">
          {!viewingUnfiled && activeTopic && (
            <div className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-4 sm:p-6 md:p-7">
              <div className="flex flex-wrap items-center justify-between gap-3 sm:gap-4 mb-5">
                <h2 className="font-editorial text-xl font-semibold text-[#161B26]">
                  Years in {activeTopic.name}
                </h2>

                <form onSubmit={handleCreateYear} className="flex gap-2.5 w-full sm:w-auto">
                  <input
                    data-testid="bank-year-input"
                    aria-label="New year subfolder"
                    type="text"
                    value={newYearName}
                    onChange={(e) => setNewYearName(e.target.value)}
                    placeholder="2026"
                    maxLength={4}
                    className="flex-1 sm:flex-none sm:w-28 min-h-[42px] px-3.5 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] font-mono focus:bg-white focus:outline-none focus:border-[#BF1E4B]"
                  />
                  <button
                    data-testid="bank-year-submit"
                    type="submit"
                    className="min-h-[42px] px-4 py-2 rounded-2xl bg-[#161B26] text-white text-[13px] font-semibold hover:bg-[#BF1E4B] transition-colors cursor-pointer"
                  >
                    + Year
                  </button>
                </form>
              </div>

              {activeTopic.years.length > 0 ? (
                <div
                  data-testid="bank-year-grid"
                  className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2.5"
                >
                  {[...activeTopic.years]
                    .sort((a, b) => Number(b.name) - Number(a.name) || b.name.localeCompare(a.name))
                    .map((yr) => {
                      const active = selectedYearId === yr.id;
                      return (
                        <div
                          key={yr.id}
                          className={`flex items-stretch rounded-2xl border overflow-hidden transition-all ${
                            active
                              ? "bg-[#FDF1F5] border-[#BF1E4B] shadow-2xs"
                              : "bg-[#FAF9F6] border-[#E8E6DF] hover:bg-white hover:border-[#F3C4D3]"
                          }`}
                        >
                          <button
                            type="button"
                            aria-pressed={active}
                            onClick={() => setSelectedYearId(yr.id)}
                            className="flex-1 min-w-0 flex items-center justify-between gap-2 px-3.5 py-2.5 text-left cursor-pointer"
                          >
                            <span
                              className={`font-mono text-[14px] font-semibold truncate ${
                                active ? "text-[#931338]" : "text-[#161B26]"
                              }`}
                            >
                              {yr.name}
                            </span>
                            <span
                              className={`text-[12px] font-mono font-semibold tabular-nums px-2 py-0.5 rounded-lg shrink-0 ${
                                active
                                  ? "bg-[#BF1E4B] text-white"
                                  : "bg-white text-[#4A5468] border border-[#E8E6DF]"
                              }`}
                            >
                              {yr.paper_count}
                            </span>
                          </button>
                          <button
                            type="button"
                            title={`Delete year ${yr.name}`}
                            aria-label={`Delete year ${yr.name}`}
                            onClick={() =>
                              handleRequestDeleteFolder(yr.id, `${activeTopic.name} / ${yr.name}`)
                            }
                            className={`px-2.5 flex items-center justify-center border-l transition-colors cursor-pointer ${
                              active
                                ? "border-[#F3C4D3] text-[#931338] hover:bg-[#FCE2EB]"
                                : "border-[#E8E6DF] text-[#596377] hover:text-[#BF1E4B] hover:bg-[#FDF1F5]"
                            }`}
                          >
                            <PrismIcon name="close" size={14} />
                          </button>
                        </div>
                      );
                    })}
                </div>
              ) : (
                <p className="text-[14px] text-[#4A5468]">
                  No year subfolders yet. Add one (e.g., <code className="font-mono">2026</code>) to file papers under {activeTopic.name}.
                </p>
              )}
            </div>
          )}

          {/* Papers List */}
          <div className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-4 sm:p-6 md:p-7">
            <div className="flex flex-wrap items-center justify-between gap-3 sm:gap-4 mb-5">
              <h2 className="font-editorial text-xl font-semibold text-[#161B26]">
                {viewingUnfiled
                  ? "Unfiled Papers"
                  : activeTopic && activeYear
                  ? `${activeTopic.name} / ${activeYear.name}`
                  : "Select a Year Subfolder"}
              </h2>
              <input
                data-testid="bank-search-input"
                aria-label="Filter papers"
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Filter papers..."
                className="w-full sm:w-auto min-h-[42px] px-4 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-full text-[14px] text-[#161B26] placeholder:text-[#596377] focus:bg-white focus:outline-none focus:border-[#BF1E4B]"
              />
            </div>

            {initialLoading ? (
              <div data-testid="bank-loading-state" className="space-y-3 animate-pulse">
                {[1, 2, 3].map((idx) => (
                  <div key={idx} className="h-20 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF]" />
                ))}
              </div>
            ) : papers.length === 0 ? (
              <div className="py-14 px-6 text-center border border-dashed border-[#E8E6DF] rounded-3xl bg-[#FAF9F6]/70">
                <p className="font-editorial text-xl font-semibold text-[#161B26] mb-1.5">
                  No papers in this folder yet
                </p>
                <p className="text-[14px] text-[#4A5468] mb-6">
                  Upload a PDF directly here or move an existing paper manually.
                </p>
                <button
                  type="button"
                  onClick={() => setUploadOpen(true)}
                  className="btn-prism min-h-[44px] px-6 py-2.5 text-[14px] cursor-pointer"
                >
                  Upload Paper Here
                </button>
              </div>
            ) : (
              <div className="divide-y divide-[#E8E6DF]">
                {papers.map((paper) => (
                  <div
                    key={paper.id}
                    data-testid="bank-paper-row"
                    className="py-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                  >
                    <div className="min-w-0 flex-1 overflow-hidden">
                      <button
                        type="button"
                        onClick={() => {
                          selectPaper(paper.id);
                          router.push(`/papers/${paper.id}/summary`);
                        }}
                        className="w-full font-editorial text-lg font-semibold text-[#161B26] hover:text-[#BF1E4B] text-left block cursor-pointer transition-colors"
                      >
                        <span className="block truncate">{paper.title}</span>
                      </button>
                      <p className="text-[14px] text-[#4A5468] mt-1 truncate">
                        {paper.authors?.join(", ") || "Unknown Authors"} • {paper.page_count} pages
                      </p>
                    </div>

                    <div className="flex items-center gap-2.5 shrink-0">
                      <PrismSelect
                        ariaLabel="Move to folder"
                        value={paper.folder_id || ""}
                        onChange={async (nextFolderId) => {
                          setErrorMsg(null);
                          try {
                            await movePaper(paper.id, nextFolderId || null);
                            await loadTree();
                            await loadPapers();
                          } catch (err: unknown) {
                            setErrorMsg(err instanceof Error ? err.message : "Could not move paper.");
                          }
                        }}
                        options={[
                          { value: "", label: "Unfiled" },
                          ...allYearOptions.map((opt) => ({ value: opt.id, label: opt.label })),
                        ]}
                        accent="ruby"
                        size="sm"
                        align="right"
                        menuMinWidth={210}
                        className="w-full sm:w-[196px]"
                      />

                      {confirmDeletePaperId === paper.id ? (
                        <div className="flex items-center gap-1.5">
                          <button
                            data-testid="confirm-delete-paper-btn"
                            type="button"
                            disabled={deletingPaperId === paper.id}
                            onClick={async () => {
                              setDeletingPaperId(paper.id);
                              setErrorMsg(null);
                              try {
                                await deletePaper(paper.id);
                                setConfirmDeletePaperId(null);
                                await loadTree();
                                await loadPapers();
                              } catch (err: unknown) {
                                setErrorMsg(
                                  err instanceof Error ? err.message : "Could not delete paper."
                                );
                              } finally {
                                setDeletingPaperId(null);
                              }
                            }}
                            className="min-h-[36px] px-3 py-1 rounded-full bg-[#BF1E4B] text-white text-[12px] font-semibold cursor-pointer disabled:opacity-60"
                          >
                            {deletingPaperId === paper.id ? "Deleting..." : "Confirm"}
                          </button>
                          <button
                            data-testid="cancel-delete-paper-btn"
                            type="button"
                            disabled={deletingPaperId === paper.id}
                            onClick={() => setConfirmDeletePaperId(null)}
                            className="min-h-[36px] px-2.5 py-1 text-[12px] font-semibold text-[#4A5468] hover:text-[#161B26] cursor-pointer"
                          >
                            Cancel
                          </button>
                        </div>
                      ) : (
                        <button
                          type="button"
                          title="Delete Paper"
                          aria-label={`Delete ${paper.title}`}
                          onClick={() => setConfirmDeletePaperId(paper.id)}
                          className="p-2 text-[#596377] hover:text-[#BF1E4B] cursor-pointer"
                        >
                          <PrismIcon name="delete" size={20} />
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {uploadOpen && (
      <UploadPaperModal
        isOpen={uploadOpen}
        onClose={() => {
          setUploadOpen(false);
          loadTree();
          loadPapers();
        }}
        defaultFolderId={!viewingUnfiled ? selectedYearId : null}
      />
      )}

      {deleteTarget && (
      <SafeDeleteFolderModal
        folderName={deleteTarget.name}
        impact={deleteTarget?.impact || null}
        busy={deleteBusy}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
      />
      )}
    </div>
  );
}
