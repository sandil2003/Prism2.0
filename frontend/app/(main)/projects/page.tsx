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
import LinkPaperModal from "@/components/projects/LinkPaperModal";

const STATUS_BADGE: Record<ReadingStatus, string> = {
  TO_READ: "bg-[#F7F8FA] text-[#646873] border-[#E5E7EB]",
  READING: "bg-[#2585F4]/10 text-[#2585F4] border-[#2585F4]/30",
  READ: "bg-emerald-50 text-emerald-700 border-emerald-200",
  KEY_REF: "bg-[#F5BE2E]/20 text-[#9a6b00] border-[#F5BE2E]/50",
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
  const [newTagColor, setNewTagColor] = useState("#7B3FF2");
  const [linkModalOpen, setLinkModalOpen] = useState(false);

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
    const timer = setTimeout(() => {
      void loadProjectsAndTags();
    }, 0);
    return () => clearTimeout(timer);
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
    <div className="max-w-7xl mx-auto px-6 md:px-10 py-8 font-sans">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-[#171717]">Research Projects</h1>
          <p className="text-xs text-[#646873] mt-1">
            Group linked papers into collections, track reading status, and export BibTeX or RIS.
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Sidebar: Projects + Collections + Tags */}
        <div className="lg:col-span-4 space-y-5">
          {/* Projects */}
          <div className="bg-white border border-[#E5E7EB] rounded-2xl p-5">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#9CA3AF] mb-3">Projects</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newProjectTitle.trim()) return;
                const created = await projectApi.create({ title: newProjectTitle.trim() });
                setNewProjectTitle("");
                setProjects((prev) => [created, ...prev]);
                setActiveProjectId(created.id);
                setSelectedCollectionId("");
              }}
              className="flex gap-2 mb-3"
            >
              <input
                type="text"
                value={newProjectTitle}
                onChange={(e) => setNewProjectTitle(e.target.value)}
                placeholder="New project name..."
                className="flex-1 px-3 py-2 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs"
              />
              <button
                type="submit"
                className="px-3.5 py-2 rounded-xl bg-[#F05A28] text-white text-xs font-semibold hover:bg-[#D94B1C] cursor-pointer"
              >
                + Create
              </button>
            </form>

            <div className="space-y-1.5">
              {projects.map((proj) => {
                const active = proj.id === activeProjectId;
                return (
                  <div
                    key={proj.id}
                    className={`flex items-center justify-between px-3 py-2.5 rounded-xl border ${
                      active ? "bg-[#FFF1EB] border-[#F05A28]/30" : "border-transparent hover:bg-[#F7F8FA]"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setActiveProjectId(proj.id);
                        setSelectedCollectionId("");
                      }}
                      className="flex items-center gap-2 text-left flex-1 cursor-pointer"
                    >
                      <span className={`material-symbols-outlined text-[18px] ${active ? "text-[#F05A28]" : "text-[#646873]"}`}>
                        workspaces
                      </span>
                      <span className="text-xs font-semibold text-[#171717] truncate">{proj.title}</span>
                    </button>
                    <span className="text-[11px] font-mono text-[#646873] bg-[#F7F8FA] px-2 py-0.5 rounded-full">
                      {proj.paper_count}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Sub-collections */}
          {activeProject && (
            <div className="bg-white border border-[#E5E7EB] rounded-2xl p-5">
              <h2 className="text-xs font-bold uppercase tracking-wider text-[#9CA3AF] mb-3">
                Sub-Collections
              </h2>
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  if (!newCollectionName.trim()) return;
                  await projectApi.createCollection(activeProject.id, { name: newCollectionName.trim() });
                  setNewCollectionName("");
                  await loadProjectDetail();
                }}
                className="flex gap-2 mb-3"
              >
                <input
                  type="text"
                  value={newCollectionName}
                  onChange={(e) => setNewCollectionName(e.target.value)}
                  placeholder="e.g. Baselines, Datasets"
                  className="flex-1 px-3 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs"
                />
                <button
                  type="submit"
                  className="px-3 py-1.5 rounded-xl bg-[#171717] text-white text-xs font-semibold cursor-pointer"
                >
                  + Add
                </button>
              </form>

              <div className="space-y-1">
                <button
                  type="button"
                  onClick={() => setSelectedCollectionId("")}
                  className={`w-full text-left px-3 py-1.5 rounded-lg text-xs font-medium cursor-pointer ${
                    selectedCollectionId === "" ? "bg-[#FFF1EB] text-[#F05A28] font-semibold" : "text-[#646873]"
                  }`}
                >
                  All Papers in Project
                </button>
                {collections.map((c) => (
                  <div key={c.id} className="flex items-center justify-between px-3 py-1.5 rounded-lg hover:bg-[#F7F8FA]">
                    <button
                      type="button"
                      onClick={() => setSelectedCollectionId(c.id)}
                      className={`text-xs flex-1 text-left cursor-pointer ${
                        selectedCollectionId === c.id ? "text-[#F05A28] font-semibold" : "text-[#171717]"
                      }`}
                    >
                      ↳ {c.name}
                    </button>
                    <button
                      type="button"
                      onClick={async () => {
                        await projectApi.deleteCollection(activeProject.id, c.id);
                        if (selectedCollectionId === c.id) setSelectedCollectionId("");
                        await loadProjectDetail();
                      }}
                      className="text-[#9CA3AF] hover:text-[#F05A28] text-xs cursor-pointer"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Custom Tags */}
          <div className="bg-white border border-[#E5E7EB] rounded-2xl p-5">
            <h2 className="text-xs font-bold uppercase tracking-wider text-[#9CA3AF] mb-3">Tags</h2>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!newTagName.trim()) return;
                const created = await tagApi.create(newTagName.trim(), newTagColor);
                setNewTagName("");
                setTags((prev) => [...prev, created]);
              }}
              className="flex gap-2 mb-3"
            >
              <input
                type="color"
                value={newTagColor}
                onChange={(e) => setNewTagColor(e.target.value)}
                className="w-8 h-8 rounded-lg border border-[#E5E7EB] cursor-pointer"
              />
              <input
                type="text"
                value={newTagName}
                onChange={(e) => setNewTagName(e.target.value)}
                placeholder="Add tag..."
                className="flex-1 px-2.5 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs"
              />
              <button type="submit" className="px-3 py-1.5 rounded-xl bg-[#171717] text-white text-xs font-semibold hover:bg-[#333] cursor-pointer">
                +
              </button>
            </form>
            <div className="flex flex-wrap gap-1.5">
              {tags.map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTagFilter((prev) => (prev === t.id ? "" : t.id))}
                  className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border cursor-pointer ${
                    tagFilter === t.id ? "ring-2 ring-[#171717]/20" : ""
                  }`}
                  style={{ backgroundColor: `${t.color}18`, color: t.color, borderColor: `${t.color}40` }}
                >
                  #{t.name}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Main Workspace: Project Papers & Export */}
        <div className="lg:col-span-8">
          {!activeProject ? (
            <div className="bg-white border border-[#E5E7EB] rounded-2xl p-12 text-center">
              <p className="text-base font-bold text-[#171717] mb-1">Create your first Research Project</p>
              <p className="text-xs text-[#646873]">
                Group papers from your Paper Bank for literature reviews, thesis chapters, or surveys without duplicating files.
              </p>
            </div>
          ) : (
            <div className="bg-white border border-[#E5E7EB] rounded-2xl p-6">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-5 pb-4 border-b border-[#E5E7EB]">
                <div>
                  <h2 className="text-xl font-bold text-[#171717]">{activeProject.title}</h2>
                  <p className="text-xs text-[#646873]">
                    Unlinking or deleting a project never deletes papers from your Paper Bank.
                  </p>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() => setLinkModalOpen(true)}
                    className="btn-primary px-4 py-2 text-xs cursor-pointer"
                  >
                    + Link Paper from Bank
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      const { blob, filename } = await projectApi.exportCitations(activeProject.id, "bibtex");
                      triggerBlobDownload(blob, filename);
                    }}
                    className="px-3.5 py-2 rounded-full bg-white border border-[#E5E7EB] text-[#171717] text-xs font-semibold hover:bg-[#F7F8FA] cursor-pointer"
                  >
                    Export .bib
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      const { blob, filename } = await projectApi.exportCitations(activeProject.id, "ris");
                      triggerBlobDownload(blob, filename);
                    }}
                    className="px-3.5 py-2 rounded-full bg-white border border-[#E5E7EB] text-[#171717] text-xs font-semibold hover:bg-[#F7F8FA] cursor-pointer"
                  >
                    Export .ris
                  </button>
                  <button
                    type="button"
                    onClick={async () => {
                      await projectApi.remove(activeProject.id);
                      setActiveProjectId(null);
                      await loadProjectsAndTags();
                    }}
                    className="p-2 text-[#9CA3AF] hover:text-[#F05A28] cursor-pointer"
                    title="Delete Project"
                  >
                    <span className="material-symbols-outlined text-[18px]">delete</span>
                  </button>
                </div>
              </div>

              {/* Filter Strip */}
              <div className="flex flex-wrap items-center gap-2 mb-4">
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="px-3 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-xl text-xs"
                >
                  <option value="">All Reading Statuses</option>
                  <option value="TO_READ">To Read</option>
                  <option value="READING">Reading</option>
                  <option value="READ">Read</option>
                  <option value="KEY_REF">Key Reference</option>
                </select>
                {tagFilter && (
                  <button
                    type="button"
                    onClick={() => setTagFilter("")}
                    className="px-2.5 py-1 rounded-full bg-[#FFF1EB] text-[#F05A28] text-xs font-semibold cursor-pointer"
                  >
                    Clear Tag Filter ✕
                  </button>
                )}
              </div>

              {projectPapers.length === 0 ? (
                <div className="py-12 text-center bg-[#F7F8FA] rounded-xl border border-dashed border-[#E5E7EB]">
                  <p className="text-sm font-semibold text-[#171717] mb-1">No papers linked yet</p>
                  <p className="text-xs text-[#646873] mb-4">Link papers from your Paper Bank into this project.</p>
                  <button
                    type="button"
                    onClick={() => setLinkModalOpen(true)}
                    className="btn-primary px-5 py-2 text-xs cursor-pointer"
                  >
                    Link Paper
                  </button>
                </div>
              ) : (
                <div className="divide-y divide-[#E5E7EB]">
                  {projectPapers.map((pp) => (
                    <div key={pp.id} className="py-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
                      <div className="min-w-0">
                        <button
                          type="button"
                          onClick={() => {
                            selectPaper(pp.paper_id);
                            router.push("/summary");
                          }}
                          className="text-sm font-bold text-[#171717] hover:text-[#F05A28] text-left truncate block cursor-pointer"
                        >
                          {pp.paper_title}
                        </button>
                        <p className="text-xs text-[#646873] truncate">
                          {pp.paper_authors?.join(", ") || "Unknown Authors"}
                          {pp.publication_year ? ` (${pp.publication_year})` : ""}
                        </p>
                        {pp.tags.length > 0 && (
                          <div className="flex flex-wrap gap-1 mt-1.5">
                            {pp.tags.map((t) => (
                              <span
                                key={t.id}
                                className="px-2 py-0.5 rounded-full text-[10px] font-semibold"
                                style={{ backgroundColor: `${t.color}18`, color: t.color }}
                              >
                                #{t.name}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>

                      <div className="flex flex-wrap items-center gap-2 shrink-0">
                        <select
                          value={pp.reading_status}
                          onChange={async (e) => {
                            await projectApi.updatePaper(activeProject.id, pp.paper_id, {
                              reading_status: e.target.value as ReadingStatus,
                            });
                            await loadProjectDetail();
                          }}
                          className={`px-2.5 py-1 rounded-full border text-[11px] font-semibold ${
                            STATUS_BADGE[pp.reading_status]
                          }`}
                        >
                          <option value="TO_READ">To Read</option>
                          <option value="READING">Reading</option>
                          <option value="READ">Read</option>
                          <option value="KEY_REF">Key Ref</option>
                        </select>

                        <select
                          value={pp.priority}
                          onChange={async (e) => {
                            await projectApi.updatePaper(activeProject.id, pp.paper_id, {
                              priority: e.target.value as PriorityLevel,
                            });
                            await loadProjectDetail();
                          }}
                          className="px-2 py-1 rounded-lg bg-[#F7F8FA] border border-[#E5E7EB] text-[11px]"
                        >
                          <option value="LOW">Low</option>
                          <option value="MEDIUM">Medium</option>
                          <option value="HIGH">High</option>
                        </select>

                        <button
                          type="button"
                          onClick={async () => {
                            await projectApi.unlinkPaper(activeProject.id, pp.paper_id);
                            await loadProjectsAndTags();
                            await loadProjectDetail();
                          }}
                          title="Unlink from project (keeps paper in Bank)"
                          className="px-2.5 py-1 rounded-lg text-[11px] text-[#646873] hover:text-[#F05A28] hover:bg-[#FFF1EB] cursor-pointer"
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

      {activeProject && (
        <LinkPaperModal
          isOpen={linkModalOpen}
          onClose={() => setLinkModalOpen(false)}
          bankPapers={bankPapers}
          linkedPaperIds={linkedPaperIds}
          collections={collections}
          onLink={async (paperId, colId) => {
            await projectApi.linkPaper(activeProject.id, { paper_id: paperId, collection_id: colId });
            await loadProjectsAndTags();
            await loadProjectDetail();
          }}
        />
      )}
    </div>
  );
}
