from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional, Tuple

import pymupdf as fitz

from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.core.config import settings
from app.database.models.models import AnalysisResult, Paper
from app.domain.value_objects import BackgroundProfileVO, ImagePayload, ParsedDocument, ParsedSection
from app.repositories.analysis_result_repository import IAnalysisResultRepository
from app.repositories.paper_repository import IPaperRepository
from app.schemas.schemas import (
    ComprehensionDocument,
    FigureResponse,
    FullAnalysisResultResponse,
    MathVisualOutput,
    RelatedWorksGapsOutput,
    SectionOverviewOutput,
    ValidationResult,
)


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
    async def regenerate_for_profile(
        self,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
    ) -> Optional[FullAnalysisResultResponse]:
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
    """Concrete implementation of IAnalysisResultsService with profile-hash caching and export."""

    def __init__(
        self,
        results_repo: IAnalysisResultRepository,
        paper_repo: IPaperRepository,
        comprehension_agent: Optional[ComprehensionAgent] = None,
    ) -> None:
        self._results_repo = results_repo
        self._paper_repo = paper_repo
        self._comprehension_agent = comprehension_agent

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

    async def regenerate_for_profile(
        self,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
    ) -> Optional[FullAnalysisResultResponse]:
        paper = await self._paper_repo.get_user_paper(paper_id, user_id)
        if not paper:
            return None

        target_hash = profile.profile_hash()
        cached = await self._results_repo.get_by_paper_and_profile(paper_id, target_hash)
        if cached:
            return await self._assemble_response(paper, paper_id, cached, profile_mismatch=False)

        sections = await self._paper_repo.get_sections_by_paper_id(paper_id)
        parsed_doc = ParsedDocument(
            title=paper.title,
            authors=paper.authors or [],
            abstract=paper.abstract or "",
            page_count=paper.page_count or 1,
            sections=[
                ParsedSection(
                    section_number=s.section_number,
                    title=s.title,
                    start_page=s.start_page,
                    end_page=s.end_page,
                    content=s.raw_content,
                    level=s.level,
                )
                for s in sections
            ],
            raw_text="\n\n".join(s.raw_content for s in sections) or (paper.abstract or paper.title),
        )

        agent = self._comprehension_agent or ComprehensionAgent()
        comp_doc = await agent.synthesize(
            doc=parsed_doc,
            profile=profile,
            images=[],
            thinking_mode=settings.LLM_THINKING_MODE,
            paper_id=paper_id,
        )

        baseline = await self._results_repo.get_by_paper_id(paper_id)
        new_result = AnalysisResult(
            paper_id=paper_id,
            profile_hash=target_hash,
            profile_snapshot=profile.to_snapshot(),
            section_count=len(comp_doc.sections),
            thinking_mode=settings.LLM_THINKING_MODE,
            model_used=getattr(agent.llm, "model_name", settings.LLM_MODEL),
            comprehension_document=comp_doc.model_dump(),
            section_overview=(baseline.section_overview if baseline else {}),
            math_visuals=(baseline.math_visuals if baseline else {}),
            related_research=(baseline.related_research if baseline else {}),
            validation_status={"passed": True, "confidence": 0.95, "issues": [], "suggested_corrections": []},
        )
        await self._results_repo.add(new_result)
        return await self._assemble_response(paper, paper_id, new_result, profile_mismatch=False)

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
            # Wrap long lines cleanly across page width
            rect = fitz.Rect(45, y, 550, 790)
            consumed = page.insert_textbox(rect, clean_line, fontsize=fontsize, fontname="helv")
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
