"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  noteApi,
  paperApi,
  projectApi,
  triggerBlobDownload,
  type NoteTemplate,
  type PaperNote,
  type PaperSectionItem,
  type ResearchProject,
} from "@/lib/api";
import MathMarkdown from "@/components/ui/MathMarkdown";

interface NotesDrawerProps {
  paperId: string;
  isOpen: boolean;
  onClose: () => void;
}

export default function NotesDrawer({ paperId, isOpen, onClose }: NotesDrawerProps) {
  const [templates, setTemplates] = useState<NoteTemplate[]>([]);
  const [notes, setNotes] = useState<PaperNote[]>([]);
  const [sections, setSections] = useState<PaperSectionItem[]>([]);
  const [projects, setProjects] = useState<ResearchProject[]>([]);

  const [activeNote, setActiveNote] = useState<PaperNote | null>(null);
  const [selectedTemplateId, setSelectedTemplateId] = useState<string>("");
  const [title, setTitle] = useState("Research Notes");
  const [contentJson, setContentJson] = useState<Record<string, unknown>>({});
  const [sectionId, setSectionId] = useState<string>("");
  const [projectId, setProjectId] = useState<string>("");

  const [previewMode, setPreviewMode] = useState(false);
  const [saveState, setSaveState] = useState<"idle" | "saving" | "saved" | "conflict">("idle");
  const saveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadWorkspaceData = useCallback(async () => {
    try {
      const [tpls, paperNotes, secs, projs] = await Promise.all([
        noteApi.listTemplates(),
        noteApi.listPaperNotes(paperId),
        paperApi.getSections(paperId).catch(() => []),
        projectApi.list().catch(() => []),
      ]);
      setTemplates(tpls);
      setNotes(paperNotes);
      setSections(secs);
      setProjects(projs);

      const defaultTpl = tpls.find((t) => t.is_default) || tpls[0];
      if (defaultTpl) setSelectedTemplateId(defaultTpl.id);

      if (paperNotes.length > 0) {
        const first = paperNotes[0];
        setActiveNote(first);
        setTitle(first.title);
        setContentJson(first.content_json || {});
        setSectionId(first.section_id || "");
        setProjectId(first.project_id || "");
        setSaveState("saved");
      } else {
        setActiveNote(null);
      }
    } catch {
      // keep drawer usable
    }
  }, [paperId]);

  useEffect(() => {
    if (!isOpen || !paperId) return;
    const timer = setTimeout(() => {
      void loadWorkspaceData();
    }, 0);
    return () => clearTimeout(timer);
  }, [isOpen, paperId, loadWorkspaceData]);

  const handleCreateNote = async () => {
    const created = await noteApi.createNote(paperId, {
      template_id: selectedTemplateId || null,
      section_id: sectionId || null,
      project_id: projectId || null,
      title: "Structured Paper Note",
      content_json: {},
    });
    setNotes((prev) => [created, ...prev]);
    setActiveNote(created);
    setTitle(created.title);
    setContentJson(created.content_json || {});
    setSaveState("saved");
  };

  const scheduleAutoSave = (
    nextTitle: string,
    nextContent: Record<string, unknown>,
    nextSection: string,
    nextProject: string
  ) => {
    if (!activeNote) return;
    if (saveTimerRef.current) clearTimeout(saveTimerRef.current);
    setSaveState("saving");

    saveTimerRef.current = setTimeout(async () => {
      try {
        const updated = await noteApi.updateNote(activeNote.id, {
          title: nextTitle,
          content_json: nextContent,
          section_id: nextSection || null,
          project_id: nextProject || null,
          expected_revision: activeNote.revision,
        });
        setActiveNote(updated);
        setNotes((prev) => prev.map((n) => (n.id === updated.id ? updated : n)));
        setSaveState("saved");
      } catch (err) {
        if (err instanceof ApiError && err.status === 409) {
          setSaveState("conflict");
        }
      }
    }, 1200);
  };

  if (!isOpen) return null;

  return (
    <aside className="fixed right-0 top-16 bottom-0 w-full sm:w-[440px] bg-white border-l border-[#E5E7EB] shadow-2xl z-40 flex flex-col font-sans">
      {/* Header */}
      <div className="px-5 py-4 border-b border-[#E5E7EB] flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2">
            <h3 className="text-sm font-bold text-[#171717]">Structured Paper Notes</h3>
            {saveState === "saving" && (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#F7F8FA] text-[#646873]">Saving...</span>
            )}
            {saveState === "saved" && activeNote && (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 font-semibold">
                Saved v{activeNote.revision}
              </span>
            )}
            {saveState === "conflict" && (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#FFF1EB] text-[#F05A28] font-semibold">
                Conflict
              </span>
            )}
          </div>
          <p className="text-[11px] text-[#9CA3AF]">Markdown + KaTeX ($...$) • Auto-saved</p>
        </div>

        <button
          type="button"
          onClick={onClose}
          className="p-1.5 rounded-lg text-[#646873] hover:text-[#171717] hover:bg-[#F7F8FA] cursor-pointer"
        >
          <span className="material-symbols-outlined text-[20px]">close</span>
        </button>
      </div>

      {/* Note Switcher & Template Creator */}
      <div className="px-5 py-3 bg-[#F7F8FA] border-b border-[#E5E7EB] space-y-2">
        <div className="flex gap-2">
          <select
            value={selectedTemplateId}
            onChange={(e) => setSelectedTemplateId(e.target.value)}
            className="flex-1 px-2.5 py-1.5 bg-white border border-[#E5E7EB] rounded-lg text-xs text-[#171717]"
          >
            {templates.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name} {t.is_default ? "(Default)" : ""}
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={handleCreateNote}
            className="px-3.5 py-1.5 rounded-full bg-[#F05A28] text-white text-xs font-semibold hover:bg-[#D94B1C] cursor-pointer shrink-0"
          >
            + New Note
          </button>
        </div>

        {notes.length > 0 && (
          <div className="flex items-center gap-1.5 overflow-x-auto pb-0.5">
            {notes.map((n) => (
              <button
                key={n.id}
                type="button"
                onClick={() => {
                  setActiveNote(n);
                  setTitle(n.title);
                  setContentJson(n.content_json || {});
                  setSectionId(n.section_id || "");
                  setProjectId(n.project_id || "");
                  setSaveState("saved");
                }}
                className={`px-2.5 py-1 rounded-full text-[11px] font-medium shrink-0 cursor-pointer ${
                  activeNote?.id === n.id
                    ? "bg-[#171717] text-white"
                    : "bg-white border border-[#E5E7EB] text-[#646873]"
                }`}
              >
                {n.title}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-5 space-y-4">
        {saveState === "conflict" && (
          <div className="p-3 rounded-xl bg-[#FFF1EB] border border-[#F05A28]/40 text-xs flex items-center justify-between">
            <span>Newer revision saved elsewhere.</span>
            <button
              type="button"
              onClick={loadWorkspaceData}
              className="px-2.5 py-1 rounded-full bg-[#F05A28] text-white font-semibold cursor-pointer"
            >
              Reload
            </button>
          </div>
        )}

        {!activeNote ? (
          <div className="py-14 text-center">
            <span className="material-symbols-outlined text-[34px] text-[#F05A28] mb-2">edit_note</span>
            <p className="text-sm font-bold text-[#171717] mb-1">No structured notes yet</p>
            <p className="text-xs text-[#646873] mb-4">
              Choose a structured template above and click <strong>+ New Note</strong>.
            </p>
          </div>
        ) : (
          <>
            <div className="space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <input
                  type="text"
                  value={title}
                  onChange={(e) => {
                    setTitle(e.target.value);
                    scheduleAutoSave(e.target.value, contentJson, sectionId, projectId);
                  }}
                  className="flex-1 px-3 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-lg text-sm font-bold text-[#171717]"
                />
                <button
                  type="button"
                  onClick={() => setPreviewMode((p) => !p)}
                  className="px-3 py-1.5 rounded-lg border border-[#E5E7EB] text-xs font-semibold text-[#7B3FF2] bg-[#7B3FF2]/5 cursor-pointer"
                >
                  {previewMode ? "Edit" : "KaTeX Preview"}
                </button>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <select
                  value={sectionId}
                  onChange={(e) => {
                    setSectionId(e.target.value);
                    scheduleAutoSave(title, contentJson, e.target.value, projectId);
                  }}
                  className="px-2.5 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-lg text-[11px] text-[#646873]"
                >
                  <option value="">Whole Paper (No section anchor)</option>
                  {sections.map((s) => (
                    <option key={s.id} value={s.id}>
                      Anchor: {s.section_number ? `${s.section_number}. ` : ""}{s.title}
                    </option>
                  ))}
                </select>

                <select
                  value={projectId}
                  onChange={(e) => {
                    setProjectId(e.target.value);
                    scheduleAutoSave(title, contentJson, sectionId, e.target.value);
                  }}
                  className="px-2.5 py-1.5 bg-[#F7F8FA] border border-[#E5E7EB] rounded-lg text-[11px] text-[#646873]"
                >
                  <option value="">Global (All Projects)</option>
                  {projects.map((p) => (
                    <option key={p.id} value={p.id}>
                      Project: {p.title}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Structured Template Fields */}
            <div className="space-y-4">
              {activeNote.template_snapshot.map((field) => {
                const rawVal = contentJson[field.field_id];
                const textVal = Array.isArray(rawVal)
                  ? rawVal.join("\n")
                  : rawVal !== undefined && rawVal !== null
                  ? String(rawVal)
                  : "";

                return (
                  <div key={field.field_id} className="p-3.5 rounded-xl border border-[#E5E7EB] bg-[#F7F8FA]/50">
                    <label className="block text-xs font-bold text-[#171717] mb-0.5">
                      {field.label}
                      {field.required && <span className="text-[#F05A28] ml-1">*</span>}
                    </label>
                    {field.helper_prompt && (
                      <p className="text-[11px] text-[#9CA3AF] mb-2">{field.helper_prompt}</p>
                    )}

                    {previewMode ? (
                      <MathMarkdown content={textVal || "_Empty_"} />
                    ) : (
                      <textarea
                        rows={field.field_type === "rating" ? 1 : 3}
                        value={textVal}
                        placeholder={
                          field.field_type === "bullet_list"
                            ? "One bullet point per line..."
                            : "Write Markdown or $LaTeX$ math..."
                        }
                        onChange={(e) => {
                          const nextVal =
                            field.field_type === "bullet_list"
                              ? e.target.value.split("\n")
                              : e.target.value;
                          const nextContent = { ...contentJson, [field.field_id]: nextVal };
                          setContentJson(nextContent);
                          scheduleAutoSave(title, nextContent, sectionId, projectId);
                        }}
                        className="w-full px-3 py-2 bg-white border border-[#E5E7EB] rounded-lg text-xs text-[#171717] focus:outline-none focus:border-[#7B3FF2]"
                      />
                    )}
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>

      {/* Footer Export */}
      {activeNote && (
        <div className="px-5 py-3 border-t border-[#E5E7EB] bg-[#F7F8FA] flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={async () => {
              await noteApi.deleteNote(activeNote.id);
              await loadWorkspaceData();
            }}
            className="text-xs text-[#646873] hover:text-[#F05A28] font-medium cursor-pointer"
          >
            Delete Note
          </button>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={async () => {
                const { blob, filename } = await noteApi.exportNote(activeNote.id, "md");
                triggerBlobDownload(blob, filename);
              }}
              className="px-3 py-1.5 rounded-full bg-white border border-[#E5E7EB] text-xs font-semibold text-[#171717] hover:bg-[#F7F8FA] cursor-pointer"
            >
              Export .md
            </button>
            <button
              type="button"
              onClick={async () => {
                const { blob, filename } = await noteApi.exportNote(activeNote.id, "pdf");
                triggerBlobDownload(blob, filename);
              }}
              className="px-3 py-1.5 rounded-full bg-[#2585F4] text-white text-xs font-semibold hover:bg-[#1c72d8] cursor-pointer"
            >
              Export .pdf
            </button>
          </div>
        </div>
      )}
    </aside>
  );
}
