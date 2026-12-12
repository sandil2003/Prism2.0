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
import PrismIcon from "@/components/ui/PrismIcon";
import PrismSelect from "@/components/ui/PrismSelect";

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
  const [saveState, setSaveState] = useState<"idle" | "saving" | "saved" | "conflict" | "error">("idle");
  const [creatingNote, setCreatingNote] = useState(false);
  const [confirmDeleteNote, setConfirmDeleteNote] = useState(false);
  const [deletingNote, setDeletingNote] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const saveTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const clearPendingSaveTimer = useCallback(() => {
    if (saveTimerRef.current) {
      clearTimeout(saveTimerRef.current);
      saveTimerRef.current = null;
    }
  }, []);

  useEffect(() => {
    return () => clearPendingSaveTimer();
  }, [clearPendingSaveTimer]);

  useEffect(() => {
    if (!isOpen) return;
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") {
        onClose();
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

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
      setConfirmDeleteNote(false);
      setActionError(null);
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
    clearPendingSaveTimer();
    setCreatingNote(true);
    setActionError(null);
    setConfirmDeleteNote(false);
    try {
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
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : "Could not create note.");
    } finally {
      setCreatingNote(false);
    }
  };

  const scheduleAutoSave = (
    nextTitle: string,
    nextContent: Record<string, unknown>,
    nextSection: string,
    nextProject: string
  ) => {
    if (!activeNote) return;
    clearPendingSaveTimer();
    setSaveState("saving");
    setActionError(null);

    const targetNoteId = activeNote.id;
    const targetRevision = activeNote.revision;

    saveTimerRef.current = setTimeout(async () => {
      saveTimerRef.current = null;
      try {
        const updated = await noteApi.updateNote(targetNoteId, {
          title: nextTitle,
          content_json: nextContent,
          section_id: nextSection || null,
          project_id: nextProject || null,
          expected_revision: targetRevision,
        });
        setActiveNote(updated);
        setNotes((prev) => prev.map((n) => (n.id === updated.id ? updated : n)));
        setSaveState("saved");
      } catch (err) {
        if (err instanceof ApiError && err.status === 409) {
          setSaveState("conflict");
        } else {
          setSaveState("error");
          setActionError(
            err instanceof Error ? err.message : "Auto-save failed. Please try editing again."
          );
        }
      }
    }, 1200);
  };

  if (!isOpen) return null;

  return (
    <>
      <div
        data-testid="notes-backdrop"
        onClick={onClose}
        className="fixed inset-0 top-[72px] bg-[#161B26]/15 backdrop-blur-[1px] z-30"
      />
      <aside
        data-testid="notes-drawer"
        role="dialog"
        aria-modal="true"
        aria-label="Structured Paper Notes"
        className="fixed right-0 top-[72px] bottom-0 h-[calc(100dvh-72px)] w-full sm:w-[460px] bg-white border-l border-[#E8E6DF] shadow-2xl z-40 flex flex-col font-sans"
      >
        <div className="h-[3px] w-full prism-hairline shrink-0" />

        {/* Header */}
        <div className="px-4 sm:px-6 py-4 border-b border-[#E8E6DF] flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2.5">
              <h3 className="font-editorial text-lg font-semibold text-[#161B26]">
                Structured Paper Notes
              </h3>
              {saveState === "saving" && (
                <span data-testid="note-save-state" className="text-[12px] px-2.5 py-0.5 rounded-full bg-[#FAF9F6] text-[#4A5468]">
                  Saving...
                </span>
              )}
              {saveState === "saved" && activeNote && (
                <span data-testid="note-save-state" className="text-[12px] px-2.5 py-0.5 rounded-full bg-[#EDFBF3] text-[#0A5C36] font-semibold">
                  Saved v{activeNote.revision}
                </span>
              )}
              {saveState === "conflict" && (
                <span data-testid="note-save-state" className="text-[12px] px-2.5 py-0.5 rounded-full bg-[#FDF1F5] text-[#931338] font-semibold">
                  Conflict
                </span>
              )}
              {saveState === "error" && (
                <span data-testid="note-save-state" className="text-[12px] px-2.5 py-0.5 rounded-full bg-[#FDF1F5] text-[#931338] font-semibold">
                  Save failed
                </span>
              )}
            </div>
          </div>

          <button
            type="button"
            aria-label="Close notes drawer"
            onClick={onClose}
            className="p-2 rounded-xl text-[#4A5468] hover:text-[#161B26] hover:bg-[#FAF9F6] cursor-pointer"
          >
            <PrismIcon name="close" size={20} />
          </button>
        </div>

        {/* Note Switcher & Template Creator */}
        <div className="px-4 sm:px-6 py-4 bg-[#FAF9F6] border-b border-[#E8E6DF] space-y-3">
          <div className="flex gap-2 sm:gap-2.5">
            <PrismSelect
              ariaLabel="Note template"
              testId="note-template-select"
              value={selectedTemplateId}
              onChange={setSelectedTemplateId}
              options={templates.map((t) => ({
                value: t.id,
                label: `${t.name}${t.is_default ? " (Default)" : ""}`,
              }))}
              placeholder="Select template..."
              accent="gold"
              size="md"
              className="flex-1 min-w-0"
              triggerClassName="bg-white border-[#E8E6DF] text-[#161B26] hover:border-[#CFCBC0]"
            />
            <button
              data-testid="create-note-btn"
              type="button"
              disabled={creatingNote}
              onClick={handleCreateNote}
              className="min-h-[42px] px-4 py-1.5 rounded-full bg-[#161B26] text-white text-[13px] font-semibold hover:bg-[#BF1E4B] transition-colors cursor-pointer shrink-0 disabled:opacity-60"
            >
              {creatingNote ? "Creating..." : "+ New Note"}
            </button>
          </div>

          {notes.length > 0 && (
            <div className="flex items-center gap-2 overflow-x-auto pb-1">
              {notes.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => {
                    clearPendingSaveTimer();
                    setActiveNote(n);
                    setTitle(n.title);
                    setContentJson(n.content_json || {});
                    setSectionId(n.section_id || "");
                    setProjectId(n.project_id || "");
                    setSaveState("saved");
                    setConfirmDeleteNote(false);
                    setActionError(null);
                  }}
                  className={`px-3.5 py-1.5 rounded-full text-[13px] font-medium shrink-0 cursor-pointer ${
                    activeNote?.id === n.id
                      ? "bg-[#161B26] text-white"
                      : "bg-white border border-[#E8E6DF] text-[#4A5468]"
                  }`}
                >
                  {n.title}
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto p-6 space-y-5">
          {actionError && (
            <div
              data-testid="note-action-error"
              role="alert"
              className="p-3.5 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[13px] text-[#931338] flex items-center justify-between gap-2"
            >
              <span>{actionError}</span>
              <button
                type="button"
                aria-label="Dismiss note error"
                onClick={() => setActionError(null)}
                className="font-bold px-1.5 cursor-pointer"
              >
                ✕
              </button>
            </div>
          )}

          {saveState === "conflict" && (
            <div className="p-4 rounded-2xl bg-[#FDF1F5] border border-[#F3C4D3] text-[13px] flex items-center justify-between">
              <span className="text-[#931338]">Newer revision saved elsewhere.</span>
              <button
                type="button"
                onClick={loadWorkspaceData}
                className="px-3.5 py-1.5 rounded-full bg-[#BF1E4B] text-white font-semibold cursor-pointer"
              >
                Reload
              </button>
            </div>
          )}

          {!activeNote ? (
            <div className="py-16 text-center">
              <PrismIcon name="edit_note" size={36} className="text-[#D89617] mb-2" />
              <p className="font-editorial text-xl font-semibold text-[#161B26] mb-1.5">
                No structured notes yet
              </p>
              <p className="text-[14px] text-[#4A5468]">
                Choose a structured template above and click <strong>+ New Note</strong>.
              </p>
            </div>
          ) : (
            <>
              <div className="space-y-3">
                <div className="flex items-center justify-between gap-2.5">
                  <input
                    type="text"
                    aria-label="Note title"
                    placeholder="Note title..."
                    value={title}
                    onChange={(e) => {
                      setTitle(e.target.value);
                      scheduleAutoSave(e.target.value, contentJson, sectionId, projectId);
                    }}
                    className="flex-1 min-h-[42px] px-3.5 py-2 bg-[#FAF9F6] border border-[#E8E6DF] rounded-xl text-[15px] font-semibold text-[#161B26]"
                  />
                  <button
                    data-testid="note-preview-toggle"
                    type="button"
                    onClick={() => setPreviewMode((p) => !p)}
                    className="min-h-[42px] px-4 py-2 rounded-xl border border-[#B6EBD0] text-[13px] font-semibold text-[#0A5C36] bg-[#EDFBF3] cursor-pointer"
                  >
                    {previewMode ? "Edit" : "KaTeX Preview"}
                  </button>
                </div>

                <div className="grid grid-cols-2 gap-2.5">
                  <PrismSelect
                    ariaLabel="Anchor section"
                    value={sectionId}
                    onChange={(nextSection) => {
                      setSectionId(nextSection);
                      scheduleAutoSave(title, contentJson, nextSection, projectId);
                    }}
                    options={[
                      { value: "", label: "Whole Paper (No section anchor)" },
                      ...sections.map((s) => ({
                        value: s.id,
                        label: `Anchor: ${s.section_number ? `${s.section_number}. ` : ""}${s.title}`,
                      })),
                    ]}
                    accent="gold"
                    size="sm"
                    className="min-w-0"
                    menuMinWidth={240}
                  />

                  <PrismSelect
                    ariaLabel="Link to project"
                    value={projectId}
                    onChange={(nextProject) => {
                      setProjectId(nextProject);
                      scheduleAutoSave(title, contentJson, sectionId, nextProject);
                    }}
                    options={[
                      { value: "", label: "Global (All Projects)" },
                      ...projects.map((p) => ({
                        value: p.id,
                        label: `Project: ${p.title}`,
                      })),
                    ]}
                    accent="cerulean"
                    size="sm"
                    align="right"
                    className="min-w-0"
                    menuMinWidth={220}
                  />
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
                  const previewContent =
                    field.field_type === "bullet_list" && textVal.trim()
                      ? textVal
                          .split("\n")
                          .map((line) => line.trim())
                          .filter(Boolean)
                          .map((line) =>
                            line.startsWith("- ") || line.startsWith("* ") ? line : `- ${line}`
                          )
                          .join("\n")
                      : textVal || "_Empty_";

                  return (
                    <div
                      key={field.field_id}
                      className="p-4 rounded-2xl border border-[#E8E6DF] bg-[#FAF9F6]/70"
                    >
                      <label className="block text-[14px] font-semibold text-[#161B26] mb-1">
                        {field.label}
                        {field.required && <span className="text-[#BF1E4B] ml-1">*</span>}
                      </label>
                      {field.helper_prompt && (
                        <p className="text-[13px] text-[#4A5468] mb-2.5">{field.helper_prompt}</p>
                      )}

                      {previewMode ? (
                        <MathMarkdown content={previewContent} />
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
                          className="w-full px-3.5 py-2.5 bg-white border border-[#E8E6DF] rounded-xl text-[14px] text-[#161B26] focus:outline-none focus:border-[#1EB36E]"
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
          <div className="px-6 py-4 border-t border-[#E8E6DF] bg-[#FAF9F6] flex flex-wrap items-center justify-between gap-3">
            {!confirmDeleteNote ? (
              <button
                data-testid="note-delete-btn"
                type="button"
                onClick={() => setConfirmDeleteNote(true)}
                className="text-[13px] text-[#4A5468] hover:text-[#BF1E4B] font-semibold cursor-pointer"
              >
                Delete Note
              </button>
            ) : (
              <div className="flex items-center gap-2">
                <button
                  data-testid="note-confirm-delete-btn"
                  type="button"
                  disabled={deletingNote}
                  onClick={async () => {
                    clearPendingSaveTimer();
                    setDeletingNote(true);
                    setActionError(null);
                    try {
                      await noteApi.deleteNote(activeNote.id);
                      await loadWorkspaceData();
                    } catch (err: unknown) {
                      setActionError(err instanceof Error ? err.message : "Could not delete note.");
                    } finally {
                      setDeletingNote(false);
                      setConfirmDeleteNote(false);
                    }
                  }}
                  className="px-3 py-1 rounded-full bg-[#BF1E4B] text-white text-[12px] font-semibold cursor-pointer disabled:opacity-60"
                >
                  {deletingNote ? "Deleting..." : "Confirm Delete"}
                </button>
                <button
                  type="button"
                  disabled={deletingNote}
                  onClick={() => setConfirmDeleteNote(false)}
                  className="text-[12px] font-semibold text-[#4A5468] hover:text-[#161B26] cursor-pointer"
                >
                  Cancel
                </button>
              </div>
            )}

            <div className="flex items-center gap-2.5">
              <button
                data-testid="note-export-md-btn"
                type="button"
                onClick={async () => {
                  setActionError(null);
                  try {
                    const { blob, filename } = await noteApi.exportNote(activeNote.id, "md");
                    triggerBlobDownload(blob, filename);
                  } catch (err: unknown) {
                    setActionError(err instanceof Error ? err.message : "Could not export Markdown.");
                  }
                }}
                className="btn-prism-ghost min-h-[38px] px-4 py-1.5 text-[13px] cursor-pointer"
              >
                Export .md
              </button>
              <button
                data-testid="note-export-pdf-btn"
                type="button"
                onClick={async () => {
                  setActionError(null);
                  try {
                    const { blob, filename } = await noteApi.exportNote(activeNote.id, "pdf");
                    triggerBlobDownload(blob, filename);
                  } catch (err: unknown) {
                    setActionError(err instanceof Error ? err.message : "Could not export PDF.");
                  }
                }}
                className="min-h-[38px] px-4 py-1.5 rounded-full bg-[#248FAD] text-white text-[13px] font-semibold hover:bg-[#14667D] transition-colors cursor-pointer"
              >
                Export .pdf
              </button>
            </div>
          </div>
        )}
      </aside>
    </>
  );
}
