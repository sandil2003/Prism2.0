"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  projectApi,
  tagApi,
  triggerBlobDownload,
  type PriorityLevel,
  type ProjectCollection,
  type ProjectPaper,
  type ReadingStatus,
  type ResearchProject,
  type Tag,
} from "@/lib/api";
import { usePaperContext } from "@/lib/context/PaperContext";
import dynamic from "next/dynamic";
import PrismIcon from "@/components/ui/PrismIcon";
import PrismSelect from "@/components/ui/PrismSelect";

const LinkPaperModal = dynamic(() => import("@/components/projects/LinkPaperModal"), {
  ssr: false,
});

const STATUS_BADGE: Record<ReadingStatus, string> = {
  TO_READ: "bg-[#FAF9F6] text-[#4A5468] border-[#E8E6DF]",
  READING: "bg-[#ECF8FC] text-[#14667D] border-[#B6E2EF]",
  READ: "bg-[#EDFBF3] text-[#0A5C36] border-[#B6EBD0]",
  KEY_REF: "bg-[#FEF9E7] text-[#925305] border-[#F6DF98]",
};

export default function ResearchProjectsPage() {
  const router = useRouter();
  const { papers: bankPapers, selectPaper } = usePaperContext();

  const [projects, setProjects] = useState<ResearchProject[]>([]);
  const [activeProjectId, setActiveProjectId] = useState<string | null>(null);
  const [collections, setCollections] = useState<ProjectCollection[]>([]);
  const [selectedCollectionId, setSelectedCollectionId] = useState<string>("");
  const [projectPapers, setProjectPapers] = useState<ProjectPaper[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);

  const [statusFilter, setStatusFilter] = useState<string>("");
  const [tagFilter, setTagFilter] = useState<string>("");
  const [newProjectTitle, setNewProjectTitle] = useState("");
  const [newCollectionName, setNewCollectionName] = useState("");
  const [newTagName, setNewTagName] = useState("");
  const [newTagColor, setNewTagColor] = useState("#248FAD");
  const [linkModalOpen, setLinkModalOpen] = useState(false);

  const [initialLoading, setInitialLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [confirmDeleteProject, setConfirmDeleteProject] = useState(false);
  const [deletingProject, setDeletingProject] = useState(false);

  const loadProjectsAndTags = useCallback(async () => {
    const [projList, tagList] = await Promise.all([
      projectApi.list().catch(() => []),
      tagApi.list().catch(() => []),
    ]);
    setProjects(projList);
    setTags(tagList);
    if (projList.length > 0 && !activeProjectId) {
      setActiveProjectId(projList[0].id);
    }
  }, [activeProjectId]);

  useEffect(() => {
    let active = true;
    const timer = setTimeout(() => {
      void loadProjectsAndTags().finally(() => {
        if (active) setInitialLoading(false);
      });
    }, 0);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [loadProjectsAndTags]);

  const loadProjectDetail = useCallback(async () => {
    if (!activeProjectId) {
      setCollections([]);
      setProjectPapers([]);
      return;
    }
    const [cols, links] = await Promise.all([
      projectApi.listCollections(activeProjectId).catch(() => []),
      projectApi
        .listPapers(activeProjectId, {
          collection_id: selectedCollectionId || undefined,
          reading_status: statusFilter || undefined,
          tag_id: tagFilter || undefined,
        })
        .catch(() => []),
    ]);
    setCollections(cols);
    setProjectPapers(links);
  }, [activeProjectId, selectedCollectionId, statusFilter, tagFilter]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadProjectDetail();
    }, 0);
    return () => clearTimeout(timer);
  }, [loadProjectDetail]);

  const activeProject = projects.find((p) => p.id === activeProjectId);
  const linkedPaperIds = new Set(projectPapers.map((pp) => pp.paper_id));

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-10 lg:px-12 py-6 md:py-12 font-sans space-y-6 md:space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-editorial text-3xl md:text-[38px] font-semibold text-[#161B26] leading-[1.15]">
            Research Projects
          </h1>
          <p className="text-[15px] text-[#4A5468] mt-1.5">
            Group linked papers into collections, track reading status, and export BibTeX or RIS.
          </p>
        </div>
      </div>

      {errorMsg && (
        <div
          data-testid="projects-error"
          role="alert"
          className="p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[14px] text-[#931338] flex items-center justify-between gap-3"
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
        {/* Left Sidebar: Projects + Collections + Tags */}
        <div className="lg:col-span-4 space-y-5 sm:space-y-6">
          {/* Projects */}
          <div className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-4 sm:p-6 md:p-7">
            <h2 className="font-editorial text-xl font-semibold text-[#161B26] mb-4">Projects</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newProjectTitle.trim()) return;
                setErrorMsg(null);
                try {
                  const created = await projectApi.create({ title: newProjectTitle.trim() });
                  setNewProjectTitle("");
                  setProjects((prev) => [created, ...prev]);
                  setActiveProjectId(created.id);
                  setSelectedCollectionId("");
                  setConfirmDeleteProject(false);
                } catch (err: unknown) {
                  setErrorMsg(err instanceof Error ? err.message : "Could not create project.");
                }
              }}
              className="flex gap-2 sm:gap-2.5 mb-4"
            >
              <input
                data-testid="project-title-input"
                type="text"
                aria-label="New project name"
                value={newProjectTitle}
                onChange={(e) => setNewProjectTitle(e.target.value)}
                placeholder="New project name..."
                className="flex-1 min-w-0 min-h-[44px] px-3.5 sm:px-4 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] text-[#161B26] placeholder:text-[#596377] focus:bg-white focus:outline-none focus:border-[#248FAD]"
              />
              <button
                data-testid="project-create-btn"
                type="submit"
                className="min-h-[44px] px-4 py-2 rounded-2xl bg-[#14667D] text-white text-[13px] font-semibold hover:bg-[#0F4D5F] transition-colors cursor-pointer shrink-0"
              >
                + Create
              </button>
            </form>

            <div className="space-y-2">
              {projects.map((proj) => {
                const active = proj.id === activeProjectId;
                return (
                  <div
                    key={proj.id}
                    className={`flex items-center justify-between px-4 py-3 rounded-2xl border transition-all ${
                      active
                        ? "bg-[#ECF8FC] border-[#B6E2EF]"
                        : "border-transparent hover:bg-[#FAF9F6]"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setActiveProjectId(proj.id);
                        setSelectedCollectionId("");
                        setConfirmDeleteProject(false);
                      }}
                      className="flex items-center gap-3 text-left flex-1 cursor-pointer min-w-0"
                    >
                      <PrismIcon name="workspaces" size={20} className={`shrink-0 ${ active ? "text-[#248FAD]" : "text-[#596377]" }`} />
                      <span className="text-[14px] font-semibold text-[#161B26] truncate">
                        {proj.title}
                      </span>
                    </button>
                    <span className="text-[13px] font-mono text-[#4A5468] bg-white border border-[#E8E6DF] px-2.5 py-0.5 rounded-full shrink-0">
                      {proj.paper_count}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Sub-collections */}
          {activeProject && (
            <div className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-4 sm:p-6 md:p-7">
              <h2 className="font-editorial text-xl font-semibold text-[#161B26] mb-4">
                Sub-Collections
              </h2>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!newCollectionName.trim()) return;
                  setErrorMsg(null);
                  try {
                    await projectApi.createCollection(activeProject.id, {
                      name: newCollectionName.trim(),
                    });
                    setNewCollectionName("");
                    await loadProjectDetail();
                  } catch (err: unknown) {
                    setErrorMsg(err instanceof Error ? err.message : "Could not create sub-collection.");
                  }
                }}
                className="flex gap-2 sm:gap-2.5 mb-4"
              >
                <input
                  type="text"
                  aria-label="Sub-collection name"
                  value={newCollectionName}
                  onChange={(e) => setNewCollectionName(e.target.value)}
                  placeholder="e.g. Baselines, Datasets"
                  className="flex-1 min-w-0 min-h-[42px] px-3.5 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] text-[#161B26] placeholder:text-[#596377] focus:bg-white focus:outline-none focus:border-[#248FAD]"
                />
                <button
                  type="submit"
                  className="min-h-[42px] px-4 py-2 rounded-2xl bg-[#161B26] text-white text-[13px] font-semibold hover:bg-[#248FAD] transition-colors cursor-pointer"
                >
                  + Add
                </button>
              </form>

              <div className="space-y-1.5">
                <button
                  type="button"
                  onClick={() => setSelectedCollectionId("")}
                  className={`w-full text-left px-3.5 py-2.5 rounded-xl text-[14px] font-medium cursor-pointer transition-colors ${
                    selectedCollectionId === ""
                      ? "bg-[#ECF8FC] text-[#14667D] font-semibold"
                      : "text-[#4A5468] hover:bg-[#FAF9F6]"
                  }`}
                >
                  All Papers in Project
                </button>
                {collections.map((c) => (
                  <div
                    key={c.id}
                    className="flex items-center justify-between px-3.5 py-2 rounded-xl hover:bg-[#FAF9F6]"
                  >
                    <button
                      type="button"
                      onClick={() => setSelectedCollectionId(c.id)}
                      className={`text-[14px] flex-1 text-left cursor-pointer ${
                        selectedCollectionId === c.id
                          ? "text-[#14667D] font-semibold"
                          : "text-[#161B26]"
                      }`}
                    >
                      ↳ {c.name}
                    </button>
                    <button
                      type="button"
                      aria-label={`Delete sub-collection ${c.name}`}
                      onClick={async () => {
                        setErrorMsg(null);
                        try {
                          await projectApi.deleteCollection(activeProject.id, c.id);
                          if (selectedCollectionId === c.id) setSelectedCollectionId("");
                          await loadProjectDetail();
                        } catch (err: unknown) {
                          setErrorMsg(
                            err instanceof Error ? err.message : "Could not delete sub-collection."
                          );
                        }
                      }}
                      className="text-[#596377] hover:text-[#BF1E4B] text-[14px] px-1.5 cursor-pointer"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Custom Tags */}
          <div className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-4 sm:p-6 md:p-7">
            <h2 className="font-editorial text-xl font-semibold text-[#161B26] mb-4">Tags</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newTagName.trim()) return;
                setErrorMsg(null);
                try {
                  const created = await tagApi.create(newTagName.trim(), newTagColor);
                  setNewTagName("");
                  setTags((prev) => [...prev, created]);
                } catch (err: unknown) {
                  setErrorMsg(err instanceof Error ? err.message : "Could not create tag.");
                }
              }}
              className="flex items-center gap-2 sm:gap-2.5 mb-4"
            >
              <input
                type="color"
                aria-label="Tag color"
                value={newTagColor}
                onChange={(e) => setNewTagColor(e.target.value)}
                className="w-10 h-10 rounded-xl border border-[#E8E6DF] cursor-pointer shrink-0"
              />
              <input
                type="text"
                aria-label="Tag name"
                value={newTagName}
                onChange={(e) => setNewTagName(e.target.value)}
                placeholder="Add tag..."
                className="flex-1 min-w-0 min-h-[42px] px-3.5 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-2xl text-[14px] text-[#161B26]"
              />
              <button
                type="submit"
                aria-label="Add tag"
                title="Add tag"
                className="w-[42px] h-[42px] shrink-0 inline-flex items-center justify-center rounded-2xl bg-[#161B26] text-white hover:bg-[#248FAD] transition-colors cursor-pointer"
              >
                <PrismIcon name="add" size={18} />
              </button>
            </form>
            <div className="flex flex-wrap gap-2">
              {tags.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTagFilter((prev) => (prev === t.id ? "" : t.id))}
                  className={`px-3.5 py-1.5 rounded-full text-[13px] font-semibold border cursor-pointer ${
                    tagFilter === t.id ? "ring-2 ring-[#161B26]/20" : ""
                  }`}
                  style={{
                    backgroundColor: `${t.color}18`,
                    color: t.color,
                    borderColor: `${t.color}40`,
                  }}
                >
                  #{t.name}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Main Workspace: Project Papers & Export */}
        <div className="lg:col-span-8">
          {initialLoading ? (
            <div
              data-testid="projects-loading-state"
              className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-6 sm:p-8 space-y-4 animate-pulse"
            >
              <div className="h-8 w-56 rounded-xl bg-[#FAF9F6]" />
              <div className="h-24 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF]" />
              <div className="h-24 rounded-2xl bg-[#FAF9F6] border border-[#E8E6DF]" />
            </div>
          ) : !activeProject ? (
            <div className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-8 sm:p-14 text-center">
              <p className="font-editorial text-2xl font-semibold text-[#161B26] mb-2">
                Create your first Research Project
              </p>
              <p className="text-[15px] text-[#4A5468] max-w-md mx-auto">
                Group papers from your Paper Bank for literature reviews, thesis chapters, or surveys without duplicating files.
              </p>
            </div>
          ) : (
            <div className="bg-white border border-[#E8E6DF] rounded-[24px] sm:rounded-[28px] p-4 sm:p-7 md:p-8">
              <div className="flex flex-wrap items-center justify-between gap-4 mb-6 pb-5 border-b border-[#E8E6DF]">
                <div>
                  <h2 className="font-editorial text-2xl md:text-3xl font-semibold text-[#161B26]">
                    {activeProject.title}
                  </h2>
                  <p className="text-[14px] text-[#4A5468] mt-1">
                    Unlinking or deleting a project never deletes papers from your Paper Bank.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2.5">
                  <button
                    data-testid="open-link-paper-btn"
                    type="button"
                    onClick={() => setLinkModalOpen(true)}
                    className="btn-prism min-h-[42px] px-5 py-2 text-[13px] cursor-pointer"
                  >
                    + Link Paper from Bank
                  </button>
                  <button
                    data-testid="export-bibtex-btn"
                    type="button"
                    onClick={async () => {
                      setErrorMsg(null);
                      try {
                        const { blob, filename } = await projectApi.exportCitations(
                          activeProject.id,
                          "bibtex"
                        );
                        triggerBlobDownload(blob, filename);
                      } catch (err: unknown) {
                        setErrorMsg(err instanceof Error ? err.message : "Could not export .bib citations.");
                      }
                    }}
                    className="btn-prism-ghost min-h-[42px] px-4 py-2 text-[13px] cursor-pointer"
                  >
                    Export .bib
                  </button>
                  <button
                    data-testid="export-ris-btn"
                    type="button"
                    onClick={async () => {
                      setErrorMsg(null);
                      try {
                        const { blob, filename } = await projectApi.exportCitations(
                          activeProject.id,
                          "ris"
                        );
                        triggerBlobDownload(blob, filename);
                      } catch (err: unknown) {
                        setErrorMsg(err instanceof Error ? err.message : "Could not export .ris citations.");
                      }
                    }}
                    className="btn-prism-ghost min-h-[42px] px-4 py-2 text-[13px] cursor-pointer"
                  >
                    Export .ris
                  </button>
                  {!confirmDeleteProject ? (
                    <button
                      type="button"
                      onClick={() => setConfirmDeleteProject(true)}
                      className="p-2 text-[#596377] hover:text-[#BF1E4B] cursor-pointer"
                      title="Delete Project"
                      aria-label={`Delete project ${activeProject.title}`}
                    >
                      <PrismIcon name="delete" size={20} />
                    </button>
                  ) : (
                    <div className="flex items-center gap-1.5">
                      <button
                        data-testid="confirm-delete-project-btn"
                        type="button"
                        disabled={deletingProject}
                        onClick={async () => {
                          setDeletingProject(true);
                          setErrorMsg(null);
                          try {
                            await projectApi.remove(activeProject.id);
                            setConfirmDeleteProject(false);
                            setActiveProjectId(null);
                            await loadProjectsAndTags();
                          } catch (err: unknown) {
                            setErrorMsg(
                              err instanceof Error ? err.message : "Could not delete project."
                            );
                          } finally {
                            setDeletingProject(false);
                          }
                        }}
                        className="min-h-[38px] px-3.5 py-1.5 rounded-full bg-[#BF1E4B] text-white text-[12px] font-semibold cursor-pointer disabled:opacity-60"
                      >
                        {deletingProject ? "Deleting..." : "Confirm Delete"}
                      </button>
                      <button
                        data-testid="cancel-delete-project-btn"
                        type="button"
                        disabled={deletingProject}
                        onClick={() => setConfirmDeleteProject(false)}
                        className="min-h-[38px] px-2.5 py-1.5 text-[12px] font-semibold text-[#4A5468] hover:text-[#161B26] cursor-pointer"
                      >
                        Cancel
                      </button>
                    </div>
                  )}
                </div>
              </div>

              {/* Filter Strip */}
              <div className="flex flex-wrap items-center gap-3 mb-5">
                <PrismSelect
                  ariaLabel="Filter by reading status"
                  value={statusFilter}
                  onChange={setStatusFilter}
                  options={[
                    { value: "", label: "All Reading Statuses" },
                    { value: "TO_READ", label: "To Read" },
                    { value: "READING", label: "Reading" },
                    { value: "READ", label: "Read" },
                    { value: "KEY_REF", label: "Key Reference" },
                  ]}
                  accent="cerulean"
                  size="md"
                  className="min-w-[190px]"
                />
                {tagFilter && (
                  <button
                    type="button"
                    onClick={() => setTagFilter("")}
                    className="min-h-[38px] px-4 py-1.5 rounded-full bg-[#FDF1F5] border border-[#F3C4D3] text-[#931338] text-[13px] font-semibold cursor-pointer"
                  >
                    Clear Tag Filter ✕
                  </button>
                )}
              </div>

              {projectPapers.length === 0 ? (
                <div className="py-14 px-6 text-center bg-[#FAF9F6] rounded-3xl border border-dashed border-[#E8E6DF]">
                  <p className="font-editorial text-xl font-semibold text-[#161B26] mb-1.5">
                    No papers linked yet
                  </p>
                  <p className="text-[14px] text-[#4A5468] mb-5">
                    Link papers from your Paper Bank into this project.
                  </p>
                  <button
                    type="button"
                    onClick={() => setLinkModalOpen(true)}
                    className="btn-prism min-h-[44px] px-6 py-2.5 text-[14px] cursor-pointer"
                  >
                    Link Paper
                  </button>
                </div>
              ) : (
                <div className="divide-y divide-[#E8E6DF]">
                  {projectPapers.map((pp) => (
                    <div
                      key={pp.id}
                      className="py-5 flex flex-col md:flex-row md:items-center justify-between gap-4"
                    >
                      <div className="min-w-0">
                        <button
                          type="button"
                          onClick={() => {
                            selectPaper(pp.paper_id);
                            router.push(`/papers/${pp.paper_id}/summary`);
                          }}
                          className="font-editorial text-lg font-semibold text-[#161B26] hover:text-[#248FAD] text-left truncate block max-w-full cursor-pointer transition-colors"
                        >
                          {pp.paper_title}
                        </button>
                        <p className="text-[14px] text-[#4A5468] truncate mt-0.5">
                          {pp.paper_authors?.join(", ") || "Unknown Authors"}
                          {pp.publication_year ? ` (${pp.publication_year})` : ""}
                        </p>
                        {pp.tags.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 mt-2">
                            {pp.tags.map((t) => (
                              <span
                                key={t.id}
                                className="px-3 py-0.5 rounded-full text-[13px] font-semibold"
                                style={{ backgroundColor: `${t.color}18`, color: t.color }}
                              >
                                #{t.name}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-2.5 shrink-0">
                        <PrismSelect
                          ariaLabel={`Reading status for ${pp.paper_title}`}
                          value={pp.reading_status}
                          onChange={async (nextStatus) => {
                            setErrorMsg(null);
                            try {
                              await projectApi.updatePaper(activeProject.id, pp.paper_id, {
                                reading_status: nextStatus as ReadingStatus,
                              });
                              await loadProjectDetail();
                            } catch (err: unknown) {
                              setErrorMsg(
                                err instanceof Error ? err.message : "Could not update reading status."
                              );
                            }
                          }}
                          options={[
                            { value: "TO_READ", label: "To Read" },
                            { value: "READING", label: "Reading" },
                            { value: "READ", label: "Read" },
                            { value: "KEY_REF", label: "Key Ref" },
                          ]}
                          accent="cerulean"
                          size="sm"
                          pill={true}
                          align="right"
                          menuMinWidth={150}
                          triggerClassName={`font-semibold ${STATUS_BADGE[pp.reading_status]}`}
                        />

                        <PrismSelect
                          ariaLabel={`Priority for ${pp.paper_title}`}
                          value={pp.priority}
                          onChange={async (nextPriority) => {
                            setErrorMsg(null);
                            try {
                              await projectApi.updatePaper(activeProject.id, pp.paper_id, {
                                priority: nextPriority as PriorityLevel,
                              });
                              await loadProjectDetail();
                            } catch (err: unknown) {
                              setErrorMsg(
                                err instanceof Error ? err.message : "Could not update priority."
                              );
                            }
                          }}
                          options={[
                            { value: "LOW", label: "Low" },
                            { value: "MEDIUM", label: "Medium" },
                            { value: "HIGH", label: "High" },
                          ]}
                          accent="cerulean"
                          size="sm"
                          align="right"
                          menuMinWidth={130}
                        />

                        <button
                          type="button"
                          onClick={async () => {
                            setErrorMsg(null);
                            try {
                              await projectApi.unlinkPaper(activeProject.id, pp.paper_id);
                              await loadProjectsAndTags();
                              await loadProjectDetail();
                            } catch (err: unknown) {
                              setErrorMsg(
                                err instanceof Error ? err.message : "Could not unlink paper."
                              );
                            }
                          }}
                          title="Unlink from project (keeps paper in Bank)"
                          className="min-h-[38px] px-3.5 py-1.5 rounded-full text-[13px] text-[#4A5468] hover:text-[#BF1E4B] hover:bg-[#FDF1F5] transition-colors cursor-pointer"
                        >
                          Unlink
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {activeProject && linkModalOpen && (
        <LinkPaperModal
          isOpen={linkModalOpen}
          onClose={() => setLinkModalOpen(false)}
          bankPapers={bankPapers}
          linkedPaperIds={linkedPaperIds}
          collections={collections}
          onLink={async (paperId, colId) => {
            await projectApi.linkPaper(activeProject.id, {
              paper_id: paperId,
              collection_id: colId,
            });
            await loadProjectsAndTags();
            await loadProjectDetail();
          }}
        />
      )}
    </div>
  );
}
