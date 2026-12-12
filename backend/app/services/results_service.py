import json
import os
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.future import select

import pymupdf as fitz

from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.agents.orchestrator.orchestrator_agent import OrchestratorAgent
from app.agents.validator.validation_agent import ValidationAgent
from app.core.cache import ICacheService, get_cache_service
from app.core.config import settings
from app.core.encryption import SecretSanitizer, build_secret_cipher
from app.core.logging import logger
from app.database.models.models import AnalysisJob, AnalysisResult, Figure, Paper
from app.domain.value_objects import BackgroundProfileVO, ImagePayload, ParsedDocument, ParsedSection, ResolvedLLMConfig
from app.repositories.analysis_result_repository import (
    IAnalysisResultRepository,
    SqlAlchemyAnalysisResultRepository,
)
from app.repositories.api_key_repository import SqlAlchemyUserApiKeyRepository
from app.repositories.job_repository import IJobRepository
from app.repositories.paper_repository import IPaperRepository, SqlAlchemyPaperRepository
from app.services.api_key_service import UserApiKeyService
from app.schemas.schemas import (
    AnalysisJobResponse,
    ComprehensionDocument,
    FigureResponse,
    FullAnalysisResultResponse,
    MathVisualOutput,
    RegenerationResponse,
    RelatedWorksGapsOutput,
    SectionOverviewOutput,
    ValidationResult,
)
from app.services.storage.file_storage_service import IFileStorageService, build_file_storage_service


class IAnalysisResultsService(ABC):
    """Abstract interface for retrieving, regenerating, and exporting analysis results."""

    @abstractmethod
    async def get_analysis_result(
        self,
        paper_id: str,
        user_id: Optional[str] = None,
        profile_hash: Optional[str] = None,
    ) -> Optional[FullAnalysisResultResponse]:
        pass

    @abstractmethod
    async def enqueue_regeneration_for_profile(
        self,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
    ) -> Optional[RegenerationResponse]:
        pass

    @abstractmethod
    async def regenerate_for_profile(
        self,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
    ) -> Optional[FullAnalysisResultResponse]:
        pass

    @abstractmethod
    async def get_figure_image(self, paper_id: str, figure_id: str, user_id: str) -> Optional[Tuple[bytes, str]]:
        pass

    @abstractmethod
    async def export_comprehension(
        self,
        paper_id: str,
        user_id: str,
        fmt: str = "md",
        profile_hash: Optional[str] = None,
    ) -> Optional[Tuple[bytes, str, str]]:
        """Return (file_bytes, media_type, filename) or None if paper/result missing."""
        pass


class AnalysisResultsService(IAnalysisResultsService):
    """
    Concrete implementation of IAnalysisResultsService with:
    - Profile-hash caching
    - Non-blocking async multimodal regeneration backed by AnalysisJob + SSE progress
    - Reloaded persisted key figures, deterministic Python validation, and AgentRun telemetry
    """

    _MIME_BY_EXT = {
        ".webp": "image/webp",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
    }

    def __init__(
        self,
        results_repo: IAnalysisResultRepository,
        paper_repo: IPaperRepository,
        job_repo: Optional[IJobRepository] = None,
        storage_service: Optional[IFileStorageService] = None,
        cache: Optional[ICacheService] = None,
        comprehension_agent: Optional[ComprehensionAgent] = None,
        validator: Optional[ValidationAgent] = None,
    ) -> None:
        self._results_repo = results_repo
        self._paper_repo = paper_repo
        self._job_repo = job_repo
        self._storage = storage_service or LocalDiskFileStorageService()
        self._cache = cache or get_cache_service()
        self._comprehension_agent = comprehension_agent
        self._validator = validator

    @classmethod
    async def load_llm_figures(
        cls,
        figures: List[Figure],
        storage: IFileStorageService,
    ) -> List[ImagePayload]:
        """Reload persisted sent_to_llm=True figures from storage as multimodal ImagePayloads."""
        payloads: List[ImagePayload] = []
        for idx, fig in enumerate(figures):
            if not fig.sent_to_llm or not fig.image_path:
                continue
            try:
                raw_bytes = await storage.read_file(fig.image_path)
                ext = os.path.splitext(fig.image_path)[1].lower()
                mime = cls._MIME_BY_EXT.get(ext, "image/webp")
                payloads.append(
                    ImagePayload(
                        figure_id=fig.figure_number or f"fig_{idx + 1}",
                        caption=fig.caption or f"Figure from page {fig.page_number or 1}",
                        mime_type=mime,
                        data_bytes=raw_bytes,
                        width_px=fig.width_px or 0,
                        height_px=fig.height_px or 0,
                    )
                )
            except Exception as exc:
                logger.warning(f"Skipping unreadable persisted figure '{fig.image_path}': {exc}")
        return payloads

    @staticmethod
    def _reconstruct_parsed_doc(paper: Paper, sections: list) -> ParsedDocument:
        parsed_sections = [
            ParsedSection(
                section_number=s.section_number,
                title=s.title,
                start_page=s.start_page,
                end_page=s.end_page,
                content=s.raw_content,
                level=s.level,
            )
            for s in sections
        ]
        markdown_parts = [f"# {paper.title}"]
        if paper.abstract:
            markdown_parts.append(f"## Abstract\n{paper.abstract}")
        for s in parsed_sections:
            markdown_parts.append(f"## {s.title}\n{s.content}")
        markdown = "\n\n".join(markdown_parts)
        return ParsedDocument(
            title=paper.title,
            authors=paper.authors or [],
            abstract=paper.abstract or "",
            page_count=paper.page_count or 1,
            sections=parsed_sections,
            raw_text="\n\n".join(s.content for s in parsed_sections) or (paper.abstract or paper.title),
            markdown=markdown,
        )

    async def _assemble_response(
        self,
        paper: Optional[Paper],
        paper_id: str,
        result: AnalysisResult,
        profile_mismatch: bool = False,
    ) -> FullAnalysisResultResponse:
        paper_title = paper.title if paper else "Research Paper Analysis"
        visualizations = await self._results_repo.get_visualizations_by_paper_id(paper_id)

        figures_raw = []
        if hasattr(self._results_repo, "get_figures_by_paper_id"):
            figures_raw = list(await self._results_repo.get_figures_by_paper_id(paper_id))

        sec_data = dict(result.section_overview or {})
        sec_data.setdefault("paper_title", paper_title)
        sec_data.setdefault("high_level_summary", "Summary not available")
        sec_data.setdefault("sections", [])

        math_data = dict(result.math_visuals or {})
        math_data.setdefault("overall_mathematical_intuition", "Mathematical intuition analysis")
        math_data.setdefault("equations", [])
        math_data.setdefault("visualizations", [])

        if visualizations:
            svg_map = {v.title: v.svg_content for v in visualizations if v.svg_content}
            for spec in math_data.get("visualizations", []):
                title = spec.get("title")
                if title in svg_map:
                    spec["svg_content"] = svg_map[title]

        related_data = dict(result.related_research or {})
        related_data.setdefault("related_works", [])
        related_data.setdefault("author_stated_gaps", [])
        related_data.setdefault("prism_inferred_gaps", [])
        related_data.setdefault("future_directions", [])

        val_data = dict(result.validation_status or {})
        val_data.setdefault("passed", True)
        val_data.setdefault("confidence", 0.95)
        val_data.setdefault("issues", [])
        val_data.setdefault("suggested_corrections", [])

        comp_obj: Optional[ComprehensionDocument] = None
        comp_raw = getattr(result, "comprehension_document", None) or {}
        if comp_raw and comp_raw.get("sections"):
            try:
                comp_obj = ComprehensionDocument(**comp_raw)
            except Exception:
                comp_obj = None

        return FullAnalysisResultResponse(
            paper_id=paper_id,
            title=paper_title,
            comprehension_document=comp_obj,
            section_count=getattr(result, "section_count", None) or (len(comp_obj.sections) if comp_obj else 0),
            profile_hash=getattr(result, "profile_hash", None),
            profile_mismatch=profile_mismatch,
            thinking_mode=getattr(result, "thinking_mode", None) or "off",
            model_used=getattr(result, "model_used", None),
            figures=[
                FigureResponse(
                    id=f.id,
                    figure_number=f.figure_number,
                    caption=f.caption,
                    image_path=f.image_path,
                    width_px=f.width_px or 0,
                    height_px=f.height_px or 0,
                    sent_to_llm=bool(f.sent_to_llm),
                    page_number=f.page_number or 1,
                    figure_type=f.figure_type or "figure",
                )
                for f in figures_raw
            ],
            section_overview=SectionOverviewOutput(**sec_data),
            math_visuals=MathVisualOutput(**math_data),
            related_research=RelatedWorksGapsOutput(**related_data),
            validation_status=ValidationResult(**val_data),
            created_at=result.created_at or datetime.utcnow(),
        )

    async def get_analysis_result(
        self,
        paper_id: str,
        user_id: Optional[str] = None,
        profile_hash: Optional[str] = None,
    ) -> Optional[FullAnalysisResultResponse]:
        paper = (
            await self._paper_repo.get_user_paper(paper_id, user_id)
            if user_id is not None
            else await self._paper_repo.get_by_id(paper_id)
        )
        if user_id is not None and not paper:
            return None

        result = None
        profile_mismatch = False
        if profile_hash and hasattr(self._results_repo, "get_by_paper_and_profile"):
            result = await self._results_repo.get_by_paper_and_profile(paper_id, profile_hash)
        if not result:
            result = await self._results_repo.get_by_paper_id(paper_id)
            if result and profile_hash and getattr(result, "profile_hash", None) not in (None, profile_hash):
                profile_mismatch = True

        if not result:
            return None

        return await self._assemble_response(paper, paper_id, result, profile_mismatch=profile_mismatch)

    async def enqueue_regeneration_for_profile(
        self,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
    ) -> Optional[RegenerationResponse]:
        """
        Check (paper_id, profile_hash) cache first; if absent, enqueue an async AnalysisJob
        so HTTP requests return 202 Accepted immediately without gateway timeouts.
        """
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            return None

        target_hash = profile.profile_hash()
        cached = await self._results_repo.get_by_paper_and_profile(paper_id, target_hash)
        if cached:
            assembled = await self._assemble_response(paper, paper_id, cached, profile_mismatch=False)
            return RegenerationResponse(
                status="CACHED",
                paper_id=paper_id,
                profile_hash=target_hash,
                result=assembled,
            )

        if self._job_repo is None:
            raise RuntimeError("Job repository is required for async profile regeneration.")

        job = AnalysisJob(
            paper_id=paper_id,
            status="QUEUED",
            current_step="Queued profile comprehension regeneration...",
            progress_percentage=10.0,
        )
        await self._job_repo.add(job)
        return RegenerationResponse(
            status="QUEUED",
            paper_id=paper_id,
            profile_hash=target_hash,
            job_id=job.id,
            job=AnalysisJobResponse(
                id=job.id,
                paper_id=job.paper_id,
                status=job.status,
                current_step=job.current_step,
                progress_percentage=job.progress_percentage,
                started_at=job.started_at or datetime.utcnow(),
            ),
        )

    @classmethod
    async def execute_regeneration_job(
        cls,
        job_id: str,
        paper_id: str,
        profile: BackgroundProfileVO,
        session_maker: async_sessionmaker[AsyncSession],
        cache: Optional[ICacheService] = None,
        storage_service: Optional[IFileStorageService] = None,
        comprehension_agent: Optional[ComprehensionAgent] = None,
        validator: Optional[ValidationAgent] = None,
    ) -> None:
        """
        Async background worker executing multimodal, validated, AgentRun-logged comprehension
        regeneration in an isolated database session with live SSE progress events.
        """
        active_cache = cache or get_cache_service()
        active_storage = storage_service or build_file_storage_service()

        async with session_maker() as bg_session:
            job = (
                await bg_session.execute(select(AnalysisJob).where(AnalysisJob.id == job_id))
            ).scalar_one_or_none()
            paper = (
                await bg_session.execute(select(Paper).where(Paper.id == paper_id))
            ).scalar_one_or_none()

            if not job or not paper:
                logger.error(f"Regeneration job {job_id} or paper {paper_id} not found.")
                return

            async def update_status(status_label: str, step: str, progress: float) -> None:
                job.status = status_label
                job.current_step = step
                job.progress_percentage = progress
                await bg_session.commit()
                await active_cache.publish(
                    f"job:{job.id}",
                    json.dumps({
                        "job_id": job.id,
                        "status": status_label,
                        "current_step": step,
                        "progress_percentage": progress,
                    }),
                )

            resolved_llm_config: Optional[ResolvedLLMConfig] = None
            try:
                paper_repo = SqlAlchemyPaperRepository(bg_session)
                results_repo = SqlAlchemyAnalysisResultRepository(bg_session)

                if comprehension_agent is None and paper.user_id:
                    resolved_llm_config = await UserApiKeyService(
                        SqlAlchemyUserApiKeyRepository(bg_session),
                        build_secret_cipher(),
                    ).resolve_active_llm_config(paper.user_id)

                sections = await paper_repo.get_sections_by_paper_id(paper_id)
                parsed_doc = cls._reconstruct_parsed_doc(paper, sections)

                # Reload persisted sent_to_llm=True figures so regeneration stays multimodal
                figures_raw = list(await results_repo.get_figures_by_paper_id(paper_id))
                loaded_images = await cls.load_llm_figures(figures_raw, active_storage)

                orchestrator = OrchestratorAgent(
                    db=bg_session,
                    comprehension_agent=comprehension_agent,
                    validator=validator,
                    llm_config=resolved_llm_config,
                )
                phase1 = await orchestrator.run_phase1_comprehension(
                    paper_id=paper_id,
                    doc=parsed_doc,
                    job_id=job.id,
                    update_progress_callback=update_status,
                    profile=profile,
                    images=loaded_images,
                    thinking_mode=settings.LLM_THINKING_MODE,
                    user_id=paper.user_id,
                )

                baseline = await results_repo.get_by_paper_id(paper_id)
                new_result = AnalysisResult(
                    paper_id=paper_id,
                    profile_hash=phase1["profile_hash"],
                    profile_snapshot=phase1["profile_snapshot"],
                    section_count=phase1["section_count"],
                    thinking_mode=phase1["thinking_mode"],
                    model_used=phase1["model_used"],
                    comprehension_document=phase1["comprehension_document"],
                    section_overview=phase1["section_overview"],
                    math_visuals=(baseline.math_visuals if baseline else {}),
                    related_research=(baseline.related_research if baseline else {}),
                    validation_status=phase1["validation_status"],
                )
                bg_session.add(new_result)

                job.status = "COMPLETED"
                job.current_step = "Comprehension document regenerated!"
                job.progress_percentage = 100.0
                job.completed_at = datetime.utcnow()
                await bg_session.commit()

                await active_cache.publish(
                    f"job:{job.id}",
                    json.dumps({
                        "job_id": job.id,
                        "status": "COMPLETED",
                        "current_step": job.current_step,
                        "progress_percentage": 100.0,
                    }),
                )
                logger.info(
                    f"Completed async multimodal regeneration for Paper {paper_id} "
                    f"(profile={profile.profile_hash()}, figures={len(loaded_images)})"
                )
            except Exception as exc:
                secrets_to_scrub = (resolved_llm_config.api_key,) if resolved_llm_config else ()
                safe_error = SecretSanitizer.sanitize_error(exc, secrets_to_scrub) if resolved_llm_config else str(exc)
                logger.error(f"Regeneration job {job_id} failed for Paper {paper_id}: {safe_error}")
                job.status = "FAILED"
                job.error_message = safe_error
                job.completed_at = datetime.utcnow()
                await bg_session.commit()
                await active_cache.publish(
                    f"job:{job.id}",
                    json.dumps({
                        "job_id": job.id,
                        "status": "FAILED",
                        "current_step": "Failed",
                        "error_message": safe_error,
                    }),
                )

    async def regenerate_for_profile(
        self,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
    ) -> Optional[FullAnalysisResultResponse]:
        """Direct multimodal + validated regeneration helper (reloads figures & logs AgentRun)."""
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            return None

        target_hash = profile.profile_hash()
        cached = await self._results_repo.get_by_paper_and_profile(paper_id, target_hash)
        if cached:
            return await self._assemble_response(paper, paper_id, cached, profile_mismatch=False)

        sections = await self._paper_repo.get_sections_by_paper_id(paper_id)
        parsed_doc = self._reconstruct_parsed_doc(paper, sections)

        figures_raw = (
            list(await self._results_repo.get_figures_by_paper_id(paper_id))
            if hasattr(self._results_repo, "get_figures_by_paper_id")
            else []
        )
        loaded_images = await self.load_llm_figures(figures_raw, self._storage)

        db_session = getattr(self._results_repo, "_session", None)
        resolved_llm_config: Optional[ResolvedLLMConfig] = None
        if db_session is not None and self._comprehension_agent is None and user_id:
            resolved_llm_config = await UserApiKeyService(
                SqlAlchemyUserApiKeyRepository(db_session),
                build_secret_cipher(),
            ).resolve_active_llm_config(user_id)

        orchestrator = OrchestratorAgent(
            db=db_session,
            comprehension_agent=self._comprehension_agent,
            validator=self._validator,
            llm_config=resolved_llm_config,
        )
        phase1 = await orchestrator.run_phase1_comprehension(
            paper_id=paper_id,
            doc=parsed_doc,
            profile=profile,
            images=loaded_images,
            thinking_mode=settings.LLM_THINKING_MODE,
            user_id=user_id,
        )

        baseline = await self._results_repo.get_by_paper_id(paper_id)
        new_result = AnalysisResult(
            paper_id=paper_id,
            profile_hash=phase1["profile_hash"],
            profile_snapshot=phase1["profile_snapshot"],
            section_count=phase1["section_count"],
            thinking_mode=phase1["thinking_mode"],
            model_used=phase1["model_used"],
            comprehension_document=phase1["comprehension_document"],
            section_overview=phase1["section_overview"],
            math_visuals=(baseline.math_visuals if baseline else {}),
            related_research=(baseline.related_research if baseline else {}),
            validation_status=phase1["validation_status"],
        )
        await self._results_repo.add(new_result)
        return await self._assemble_response(paper, paper_id, new_result, profile_mismatch=False)

    async def get_figure_image(
        self,
        paper_id: str,
        figure_id: str,
        user_id: str,
    ) -> Optional[Tuple[bytes, str]]:
        """Load tenant-authorized extracted figure bytes and MIME type from storage."""
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            return None
        figures = list(await self._results_repo.get_figures_by_paper_id(paper_id))
        target = next((f for f in figures if f.id == figure_id or f.figure_number == figure_id), None)
        if not target or not target.image_path:
            return None
        try:
            data = await self._storage.read_file(target.image_path)
        except Exception:
            return None
        ext = os.path.splitext(target.image_path)[1].lower()
        mime = self._MIME_BY_EXT.get(ext, "image/webp")
        return data, mime

    @staticmethod
    def _render_comprehension_markdown(res: FullAnalysisResultResponse) -> str:
        comp = res.comprehension_document
        lines = [f"# {res.title}", ""]
        if comp:
            lines.append(f"> {comp.executive_takeaway}")
            lines.append("")
            for sec in comp.sections:
                lines.append(f"## {sec.order}. {sec.title}")
                lines.append("")
                lines.append(sec.summary)
                lines.append("")
                for kp in sec.key_points:
                    lines.append(f"- {kp}")
                if sec.terminology:
                    lines.append("")
                    lines.append("**Key Terminology:**")
                    for term in sec.terminology:
                        lines.append(f"- **{term.term}**: {term.simple_explanation}")
                lines.append("")
        else:
            lines.append(res.section_overview.high_level_summary)
        return "\n".join(lines).strip() + "\n"

    @staticmethod
    def _markdown_to_pdf_bytes(markdown_text: str) -> bytes:
        doc = fitz.open()
        page = doc.new_page()
        y = 50
        for raw_line in markdown_text.splitlines():
            if y > 770:
                page = doc.new_page()
                y = 50
            fontsize = 15 if raw_line.startswith("# ") else (12 if raw_line.startswith("## ") else 10)
            clean_line = raw_line.lstrip("#> ").strip()
            if not clean_line:
                y += 8
                continue
            rect = fitz.Rect(45, y, 550, 790)
            page.insert_textbox(rect, clean_line, fontsize=fontsize, fontname="helv")
            lines_est = max(1, (len(clean_line) // 85) + 1)
            y += max(16, lines_est * (fontsize + 4))
        return doc.tobytes()

    async def export_comprehension(
        self,
        paper_id: str,
        user_id: str,
        fmt: str = "md",
        profile_hash: Optional[str] = None,
    ) -> Optional[Tuple[bytes, str, str]]:
        res = await self.get_analysis_result(paper_id, user_id=user_id, profile_hash=profile_hash)
        if not res:
            return None

        md = self._render_comprehension_markdown(res)
        safe_slug = "".join(c if c.isalnum() else "_" for c in res.title)[:50].strip("_") or "paper"
        if fmt.lower() == "pdf":
            return self._markdown_to_pdf_bytes(md), "application/pdf", f"{safe_slug}_comprehension.pdf"
        return md.encode("utf-8"), "text/markdown; charset=utf-8", f"{safe_slug}_comprehension.md"