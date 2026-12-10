from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import pymupdf as fitz

from app.database.models.note_models import NoteTemplate, PaperNote
from app.repositories.note_repository import INoteRepository
from app.repositories.paper_repository import IPaperRepository
from app.repositories.project_repository import IProjectRepository
from app.schemas.note_schemas import (
    NoteTemplateCreateRequest,
    NoteTemplateResponse,
    NoteTemplateUpdateRequest,
    PaperNoteCreateRequest,
    PaperNoteResponse,
    PaperNoteUpdateRequest,
    TemplateFieldSchema,
)

# Built-in system presets (seeded on startup and lazily ensured if empty)
SYSTEM_NOTE_PRESETS: List[Dict[str, Any]] = [
    {
        "id": "preset_standard_academic",
        "name": "Standard Academic Summary",
        "description": "Default 7-section structured template for thorough research paper comprehension.",
        "is_default": True,
        "fields_schema": [
            {"field_id": "problem_statement", "label": "Problem Statement & Motivation", "helper_prompt": "What problem does this paper solve and why does it matter?", "field_type": "markdown", "required": True},
            {"field_id": "core_methodology", "label": "Core Methodology", "helper_prompt": "How does the proposed method, model, or algorithm work?", "field_type": "markdown", "required": True},
            {"field_id": "key_findings", "label": "Key Findings & Contributions", "helper_prompt": "What are the main theoretical or empirical contributions?", "field_type": "bullet_list", "required": False},
            {"field_id": "datasets_metrics", "label": "Datasets, Benchmarks & Metrics", "helper_prompt": "Which datasets, baselines, and evaluation metrics were used?", "field_type": "markdown", "required": False},
            {"field_id": "limitations", "label": "Limitations & Weaknesses", "helper_prompt": "What assumptions, failure cases, or bottlenecks exist?", "field_type": "markdown", "required": False},
            {"field_id": "personal_takeaways", "label": "Personal Takeaways", "helper_prompt": "Key insights in your own words (supports KaTeX $...$).", "field_type": "markdown", "required": False},
            {"field_id": "future_work", "label": "Future Work / Follow-Up Ideas", "helper_prompt": "Open questions or experiments inspired by this paper.", "field_type": "bullet_list", "required": False},
        ],
    },
    {
        "id": "preset_lit_review",
        "name": "Literature Review Matrix",
        "description": "Compact comparative synthesis tailored for survey and thesis writing.",
        "is_default": False,
        "fields_schema": [
            {"field_id": "research_question", "label": "Research Question", "helper_prompt": "Primary hypothesis or problem tackled.", "field_type": "markdown", "required": True},
            {"field_id": "approach_summary", "label": "Approach Summary", "helper_prompt": "Core technique and novelty delta.", "field_type": "markdown", "required": True},
            {"field_id": "results_comparison", "label": "Quantitative Comparison", "helper_prompt": "Headline numbers vs. prior state-of-the-art.", "field_type": "markdown", "required": False},
            {"field_id": "relevance_score", "label": "Relevance to Project", "helper_prompt": "1-5 rating and short rationale.", "field_type": "rating", "required": False},
        ],
    },
    {
        "id": "preset_critical_appraisal",
        "name": "Critical Appraisal",
        "description": "Peer-review style evaluation of methodology rigor, threats to validity, and reproducibility.",
        "is_default": False,
        "fields_schema": [
            {"field_id": "strengths", "label": "Technical Strengths", "helper_prompt": "What is convincing and well-executed?", "field_type": "bullet_list", "required": True},
            {"field_id": "validity_threats", "label": "Threats to Validity", "helper_prompt": "Data leakage, weak baselines, statistical flaws, or unverified claims.", "field_type": "bullet_list", "required": True},
            {"field_id": "reproducibility", "label": "Reproducibility Assessment", "helper_prompt": "Code, hyperparameters, and compute clarity.", "field_type": "markdown", "required": False},
        ],
    },
    {
        "id": "preset_cornell_notes",
        "name": "Cornell Research Notes",
        "description": "Cue questions, detailed reading notes, and a concise bottom-line summary.",
        "is_default": False,
        "fields_schema": [
            {"field_id": "cues_questions", "label": "Cues & Key Questions", "helper_prompt": "Prompts and questions raised while reading.", "field_type": "bullet_list", "required": True},
            {"field_id": "detailed_notes", "label": "Detailed Reading Notes", "helper_prompt": "Main derivations, figures, and observations.", "field_type": "markdown", "required": True},
            {"field_id": "bottom_summary", "label": "Bottom-Line Summary", "helper_prompt": "Two-sentence recap of the paper.", "field_type": "markdown", "required": False},
        ],
    },
]


class NoteError(Exception):
    """Domain exception for Note Templates and Paper Notes."""

    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class INoteService(ABC):
    """Contract for structured academic note templates and paper notes."""

    @abstractmethod
    async def list_templates(self, user_id: str) -> List[NoteTemplateResponse]:
        pass

    @abstractmethod
    async def create_template(self, user_id: str, data: NoteTemplateCreateRequest) -> NoteTemplateResponse:
        pass

    @abstractmethod
    async def update_template(
        self, user_id: str, template_id: str, data: NoteTemplateUpdateRequest
    ) -> NoteTemplateResponse:
        pass

    @abstractmethod
    async def delete_template(self, user_id: str, template_id: str) -> bool:
        pass

    @abstractmethod
    async def list_paper_notes(
        self,
        user_id: str,
        paper_id: str,
        project_id: Optional[str] = None,
        section_id: Optional[str] = None,
    ) -> List[PaperNoteResponse]:
        pass

    @abstractmethod
    async def create_note(self, user_id: str, paper_id: str, data: PaperNoteCreateRequest) -> PaperNoteResponse:
        pass

    @abstractmethod
    async def update_note(self, user_id: str, note_id: str, data: PaperNoteUpdateRequest) -> PaperNoteResponse:
        pass

    @abstractmethod
    async def delete_note(self, user_id: str, note_id: str) -> bool:
        pass

    @abstractmethod
    async def search_notes(
        self,
        user_id: str,
        query: str,
        project_id: Optional[str] = None,
        paper_id: Optional[str] = None,
    ) -> List[PaperNoteResponse]:
        pass

    @abstractmethod
    async def export_note(self, user_id: str, note_id: str, fmt: str = "md") -> Tuple[bytes, str, str]:
        pass


class NoteService(INoteService):
    """Concrete implementation of INoteService with template snapshot versioning & optimistic locking."""

    def __init__(
        self,
        note_repo: INoteRepository,
        paper_repo: IPaperRepository,
        project_repo: Optional[IProjectRepository] = None,
    ) -> None:
        self._note_repo = note_repo
        self._paper_repo = paper_repo
        self._project_repo = project_repo

    @staticmethod
    def _to_template_response(tpl: NoteTemplate) -> NoteTemplateResponse:
        fields = [TemplateFieldSchema(**f) for f in (tpl.fields_schema or [])]
        return NoteTemplateResponse(
            id=tpl.id,
            user_id=tpl.user_id,
            name=tpl.name,
            description=tpl.description,
            is_system_preset=bool(tpl.is_system_preset),
            is_default=bool(tpl.is_default),
            version=tpl.version or 1,
            fields_schema=fields,
            created_at=tpl.created_at or datetime.utcnow(),
        )

    @staticmethod
    def _to_note_response(note: PaperNote) -> PaperNoteResponse:
        snapshot = [TemplateFieldSchema(**f) for f in (note.template_snapshot or [])]
        return PaperNoteResponse(
            id=note.id,
            user_id=note.user_id,
            paper_id=note.paper_id,
            template_id=note.template_id,
            section_id=note.section_id,
            project_id=note.project_id,
            title=note.title,
            template_version=note.template_version or 1,
            template_snapshot=snapshot,
            content_json=note.content_json or {},
            rendered_markdown=note.rendered_markdown or "",
            revision=note.revision or 1,
            created_at=note.created_at or datetime.utcnow(),
            updated_at=note.updated_at or datetime.utcnow(),
        )

    @staticmethod
    def _render_markdown(title: str, snapshot: List[Dict[str, Any]], content: Dict[str, Any]) -> str:
        lines = [f"# {title}", ""]
        for field in snapshot:
            fid = field["field_id"]
            label = field["label"]
            val = content.get(fid)
            lines.append(f"## {label}")
            if isinstance(val, list):
                for item in val:
                    lines.append(f"- {item}")
            elif val is not None and str(val).strip():
                lines.append(str(val).strip())
            else:
                lines.append("_Not filled yet._")
            lines.append("")
        return "\n".join(lines).strip() + "\n"

    async def _ensure_presets(self) -> None:
        if await self._note_repo.get_default_template():
            return
        for preset in SYSTEM_NOTE_PRESETS:
            existing = await self._note_repo.get_template(preset["id"])
            if not existing:
                await self._note_repo.add_template(
                    NoteTemplate(
                        id=preset["id"],
                        user_id=None,
                        name=preset["name"],
                        description=preset["description"],
                        is_system_preset=True,
                        is_default=preset["is_default"],
                        version=1,
                        fields_schema=preset["fields_schema"],
                    )
                )

    async def list_templates(self, user_id: str) -> List[NoteTemplateResponse]:
        await self._ensure_presets()
        templates = await self._note_repo.list_templates(user_id)
        return [self._to_template_response(t) for t in templates]

    async def create_template(self, user_id: str, data: NoteTemplateCreateRequest) -> NoteTemplateResponse:
        tpl = NoteTemplate(
            user_id=user_id,
            name=data.name.strip(),
            description=data.description,
            is_system_preset=False,
            is_default=False,
            version=1,
            fields_schema=[f.model_dump() for f in data.fields_schema],
        )
        await self._note_repo.add_template(tpl)
        return self._to_template_response(tpl)

    async def update_template(
        self, user_id: str, template_id: str, data: NoteTemplateUpdateRequest
    ) -> NoteTemplateResponse:
        tpl = await self._note_repo.get_template(template_id)
        if not tpl:
            raise NoteError("Note template not found.", 404)
        if tpl.is_system_preset:
            raise NoteError("Built-in system presets are read-only.", 403)
        if tpl.user_id != user_id:
            raise NoteError("Note template not found.", 404)

        if data.name is not None:
            tpl.name = data.name.strip()
        if data.description is not None:
            tpl.description = data.description
        if data.fields_schema is not None:
            tpl.fields_schema = [f.model_dump() for f in data.fields_schema]
            tpl.version = (tpl.version or 1) + 1
        tpl.updated_at = datetime.utcnow()
        await self._note_repo.session.flush()
        return self._to_template_response(tpl)

    async def delete_template(self, user_id: str, template_id: str) -> bool:
        tpl = await self._note_repo.get_template(template_id)
        if not tpl:
            raise NoteError("Note template not found.", 404)
        if tpl.is_system_preset:
            raise NoteError("Built-in system presets cannot be deleted.", 403)
        if tpl.user_id != user_id:
            raise NoteError("Note template not found.", 404)
        await self._note_repo.delete_template(tpl)
        return True

    async def _validate_scope(
        self, user_id: str, paper_id: str, section_id: Optional[str], project_id: Optional[str]
    ) -> None:
        if section_id is not None:
            sections = await self._paper_repo.get_sections_by_paper_id(paper_id)
            if not any(s.id == section_id for s in sections):
                raise NoteError("Anchored section_id does not belong to this paper.", 400)
        if project_id is not None and self._project_repo is not None:
            if not await self._project_repo.get_user_project(user_id, project_id):
                raise NoteError("Scoped project not found.", 404)

    async def list_paper_notes(
        self,
        user_id: str,
        paper_id: str,
        project_id: Optional[str] = None,
        section_id: Optional[str] = None,
    ) -> List[PaperNoteResponse]:
        if not await self._paper_repo.get_user_paper(paper_id, user_id):
            raise NoteError("Paper not found.", 404)
        notes = await self._note_repo.list_paper_notes(user_id, paper_id, project_id=project_id, section_id=section_id)
        return [self._to_note_response(n) for n in notes]

    async def create_note(self, user_id: str, paper_id: str, data: PaperNoteCreateRequest) -> PaperNoteResponse:
        if not await self._paper_repo.get_user_paper(paper_id, user_id):
            raise NoteError("Paper not found.", 404)
        await self._ensure_presets()
        await self._validate_scope(user_id, paper_id, data.section_id, data.project_id)

        if data.template_id:
            tpl = await self._note_repo.get_template(data.template_id)
            if not tpl or (not tpl.is_system_preset and tpl.user_id != user_id):
                raise NoteError("Note template not found.", 404)
        else:
            tpl = await self._note_repo.get_default_template()

        snapshot = list(tpl.fields_schema) if tpl else []
        tpl_version = (tpl.version or 1) if tpl else 1
        rendered = self._render_markdown(data.title, snapshot, data.content_json)

        note = PaperNote(
            user_id=user_id,
            paper_id=paper_id,
            template_id=tpl.id if tpl else None,
            section_id=data.section_id,
            project_id=data.project_id,
            title=data.title.strip() or "Research Notes",
            template_version=tpl_version,
            template_snapshot=snapshot,
            content_json=data.content_json,
            rendered_markdown=rendered,
            revision=1,
        )
        await self._note_repo.add(note)
        return self._to_note_response(note)

    async def update_note(self, user_id: str, note_id: str, data: PaperNoteUpdateRequest) -> PaperNoteResponse:
        note = await self._note_repo.get_user_note(user_id, note_id)
        if not note:
            raise NoteError("Paper note not found.", 404)

        if data.expected_revision != note.revision:
            raise NoteError(
                f"Note revision conflict: expected {data.expected_revision}, current is {note.revision}.",
                409,
            )

        await self._validate_scope(user_id, note.paper_id, data.section_id, data.project_id)

        if data.title is not None:
            note.title = data.title.strip() or note.title
        if data.section_id is not None:
            note.section_id = data.section_id
        if data.project_id is not None:
            note.project_id = data.project_id
        if data.content_json is not None:
            note.content_json = data.content_json

        note.rendered_markdown = self._render_markdown(
            note.title, note.template_snapshot or [], note.content_json or {}
        )
        note.revision = (note.revision or 1) + 1
        note.updated_at = datetime.utcnow()
        await self._note_repo.update(note)
        return self._to_note_response(note)

    async def delete_note(self, user_id: str, note_id: str) -> bool:
        note = await self._note_repo.get_user_note(user_id, note_id)
        if not note:
            raise NoteError("Paper note not found.", 404)
        return await self._note_repo.delete(note.id)

    async def search_notes(
        self,
        user_id: str,
        query: str,
        project_id: Optional[str] = None,
        paper_id: Optional[str] = None,
    ) -> List[PaperNoteResponse]:
        if not query.strip():
            return []
        notes = await self._note_repo.search_notes(user_id, query, project_id=project_id, paper_id=paper_id)
        return [self._to_note_response(n) for n in notes]

    async def export_note(self, user_id: str, note_id: str, fmt: str = "md") -> Tuple[bytes, str, str]:
        note = await self._note_repo.get_user_note(user_id, note_id)
        if not note:
            raise NoteError("Paper note not found.", 404)

        md = note.rendered_markdown or self._render_markdown(
            note.title, note.template_snapshot or [], note.content_json or {}
        )
        slug = "".join(c if c.isalnum() else "_" for c in note.title)[:40].strip("_") or "note"
        if fmt.lower() == "pdf":
            doc = fitz.open()
            page = doc.new_page()
            y = 50
            for raw_line in md.splitlines():
                if y > 770:
                    page = doc.new_page()
                    y = 50
                fontsize = 14 if raw_line.startswith("# ") else (11 if raw_line.startswith("## ") else 10)
                clean = raw_line.lstrip("# ").strip()
                if not clean:
                    y += 8
                    continue
                page.insert_textbox(fitz.Rect(45, y, 550, 790), clean, fontsize=fontsize, fontname="helv")
                y += max(16, ((len(clean) // 85) + 1) * (fontsize + 4))
            return doc.tobytes(), "application/pdf", f"{slug}.pdf"
        return md.encode("utf-8"), "text/markdown; charset=utf-8", f"{slug}.md"
