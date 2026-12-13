import asyncio
import os
import tempfile
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, Optional
from sqlalchemy.future import select

from app.agents.orchestrator.orchestrator_agent import OrchestratorAgent
from app.core.logging import logger
from app.database.models.auth_models import UserBackgroundProfile
from app.database.models.models import AnalysisResult, Citation, Equation, Figure, PaperSection, Visualization
from app.domain.value_objects import BackgroundProfileVO, ImagePayload
from app.schemas.schemas import VisualizationSpec
from app.services.chunking.smart_chunker import IDocumentChunker, SectionAwareSmartChunker
from app.services.document_parser.figure_filter import FigureFilterService
from app.services.document_parser.pdf_parser import IDocumentParser, build_document_parser
from app.services.embeddings.embedding_service import EmbeddingService
from app.services.storage.file_storage_service import IFileStorageService, build_file_storage_service
from app.services.visualization.graph_tool import GraphGeneratorTool, IGraphGeneratorTool
from app.workers.pipeline.pipeline_context import PipelineContext


class IPipelineStage(ABC):
    """Abstract interface for sequential processing stages in paper analysis pipeline."""

    @abstractmethod
    async def process(self, context: PipelineContext) -> None:
        pass


class DoclingParsingStage(IPipelineStage):
    """Parses layout-aware Markdown, sections, equations, citations, and figures via Docling (single pass)."""

    def __init__(
        self,
        parser: Optional[IDocumentParser] = None,
        storage: Optional[IFileStorageService] = None,
    ) -> None:
        self._parser = parser
        self._storage = storage

    async def process(self, context: PipelineContext) -> None:
        await context.report_progress("DOCLING_PARSING", "Parsing PDF layout, tables & figures...", 15.0)
        paper = context.paper
        if not paper:
            raise ValueError("Paper entity missing from pipeline context")

        parser = self._parser or build_document_parser()
        storage = self._storage or build_file_storage_service()

        if paper.file_path.startswith("s3://") or not os.path.exists(paper.file_path):
            pdf_bytes = await storage.read_file(paper.file_path)
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_pdf = os.path.join(tmp_dir, "input.pdf")
                with open(tmp_pdf, "wb") as f:
                    f.write(pdf_bytes)
                doc = await asyncio.to_thread(parser.parse, tmp_pdf)
        else:
            doc = await asyncio.to_thread(parser.parse, paper.file_path)
        context.parsed_doc = doc

        if not paper.title or paper.title == "Untitled Paper":
            paper.title = doc.title
        if not paper.authors:
            paper.authors = doc.authors
        if not paper.abstract:
            paper.abstract = doc.abstract
        paper.page_count = doc.page_count
        paper.ocr_applied = doc.ocr_applied

        for idx, sec in enumerate(doc.sections):
            context.session.add(
                PaperSection(
                    paper_id=paper.id,
                    section_number=sec.section_number,
                    title=sec.title,
                    level=sec.level,
                    order_index=idx,
                    start_page=sec.start_page,
                    end_page=sec.end_page,
                    raw_content=sec.content,
                )
            )

        for eq in doc.equations:
            context.session.add(
                Equation(
                    paper_id=paper.id,
                    equation_number=eq.get("equation_number"),
                    raw_text=eq.get("raw_text", ""),
                    latex=eq.get("latex", ""),
                    page_number=eq.get("page_number", 1),
                )
            )

        for cit in doc.citations:
            context.session.add(
                Citation(
                    paper_id=paper.id,
                    citation_key=cit.get("citation_key"),
                    title=cit.get("title", "Cited Reference"),
                    authors=cit.get("authors") or [],
                    year=cit.get("year"),
                    venue=cit.get("venue"),
                    doi=cit.get("doi"),
                    url=cit.get("url"),
                    citation_context=cit.get("citation_context"),
                    raw_reference=cit.get("raw_reference", ""),
                )
            )

        await context.session.commit()
        logger.info(
            f"Completed DoclingParsingStage for Paper {paper.id}: "
            f"{len(doc.sections)} sections, {len(doc.citations)} citations, "
            f"{len(doc.figures)} figures (ocr={doc.ocr_applied})"
        )


# Backward-compatible alias for any callers importing ParsingStage
ParsingStage = DoclingParsingStage


class FigureFilterStage(IPipelineStage):
    """
    Filters, downscales (<=1024px), compresses to WebP/JPEG via asyncio.to_thread,
    and persists compact figure images before multimodal synthesis.
    """

    def __init__(
        self,
        figure_filter: Optional[FigureFilterService] = None,
        storage: Optional[IFileStorageService] = None,
    ) -> None:
        self._filter = figure_filter or FigureFilterService()
        self._storage = storage or build_file_storage_service()

    async def process(self, context: PipelineContext) -> None:
        await context.report_progress("IMAGE_FILTERING", "Selecting & optimizing key figures...", 30.0)
        doc = context.parsed_doc
        if not doc or not doc.figures:
            context.filtered_figures = []
            return

        payloads, selected_indices = await asyncio.to_thread(self._filter.filter_and_resize, doc.figures)
        context.filtered_figures = payloads
        payload_by_index: Dict[int, ImagePayload] = dict(zip(selected_indices, payloads))
        ext = self._filter.file_extension

        for idx, fig in enumerate(doc.figures):
            if idx in payload_by_index:
                selected_payload = payload_by_index[idx]
                save_bytes = selected_payload.data_bytes
                save_w = selected_payload.width_px
                save_h = selected_payload.height_px
                is_selected = True
            else:
                save_bytes, save_w, save_h, ext, _ = await asyncio.to_thread(
                    self._filter.compress_for_storage, fig.image_bytes
                )
                is_selected = False

            image_path = await self._storage.save_figure(
                context.paper_id,
                f"fig_{idx + 1}{ext}",
                save_bytes,
            )
            context.session.add(
                Figure(
                    paper_id=context.paper_id,
                    figure_number=fig.figure_number,
                    caption=fig.caption,
                    image_path=image_path,
                    width_px=save_w,
                    height_px=save_h,
                    sent_to_llm=is_selected,
                    page_number=fig.page_number,
                    figure_type=fig.figure_type,
                )
            )
        await context.session.commit()
        logger.info(
            f"Completed FigureFilterStage for Paper {context.paper_id}: "
            f"{len(payloads)} compressed ({ext}) figures queued for LLM"
        )


class ChunkingStage(IPipelineStage):
    """Splits structured sections into semantic chunks preserving hierarchy."""

    def __init__(self, chunker: Optional[IDocumentChunker] = None) -> None:
        self._chunker = chunker or SectionAwareSmartChunker()

    async def process(self, context: PipelineContext) -> None:
        if not context.parsed_doc:
            raise ValueError("ParsedDocument missing from context in ChunkingStage")
        context.chunks = self._chunker.chunk_document(context.parsed_doc)
        logger.info(f"Completed ChunkingStage for Paper {context.paper_id}: {len(context.chunks)} chunks")


class EmbeddingStage(IPipelineStage):
    """Generates vector representations and persists chunk embeddings."""

    async def process(self, context: PipelineContext) -> None:
        if not context.chunks:
            return
        embedding_service = EmbeddingService(context.session)
        await embedding_service.embed_and_store_chunks(context.paper_id, context.chunks)
        await context.session.commit()
        logger.info(f"Completed EmbeddingStage for Paper {context.paper_id}")


class MultiAgentAnalysisStage(IPipelineStage):
    """
    Pure 2-Call Planned Analysis Stage:
    Loads active user background profile and executes OrchestratorAgent.run_planned_analysis
    (Call #1 PlannerAgent -> 0-LLM tool workers -> Call #2 Unified Synthesizer -> 0-LLM visuals/validation).
    """

    def __init__(self, orchestrator: Optional[OrchestratorAgent] = None) -> None:
        self._orchestrator = orchestrator

    async def process(self, context: PipelineContext) -> None:
        if not context.parsed_doc:
            raise ValueError("ParsedDocument missing from context in MultiAgentAnalysisStage")

        if context.user_profile is None and context.paper and context.paper.user_id:
            stmt = select(UserBackgroundProfile).where(UserBackgroundProfile.user_id == context.paper.user_id)
            prof = (await context.session.execute(stmt)).scalar_one_or_none()
            if prof:
                context.user_profile = BackgroundProfileVO(
                    academic_level=prof.academic_level,
                    domain_familiarity=prof.domain_familiarity,
                    math_comfort_level=prof.math_comfort_level,
                    preferred_explanation_style=prof.preferred_explanation_style,
                    primary_field=prof.primary_field,
                )

        orchestrator = self._orchestrator or OrchestratorAgent(
            context.session,
            llm_config=context.llm_config,
        )
        results = await orchestrator.run_planned_analysis(
            paper_id=context.paper_id,
            doc=context.parsed_doc,
            job_id=context.job_id,
            update_progress_callback=context.update_progress,
            profile=context.user_profile,
            images=context.filtered_figures,
            thinking_mode=context.thinking_mode,
            db=context.session,
            user_id=context.paper.user_id if context.paper else None,
        )
        context.analysis_results = results
        logger.info(f"Completed 2-call MultiAgentAnalysisStage for Paper {context.paper_id}")


class VisualizationRenderingStage(IPipelineStage):
    """Persists MathVisualAgent tool-rendered graphs (or renders unrendered specs via GraphGeneratorTool)."""

    def __init__(
        self,
        storage: Optional[IFileStorageService] = None,
        graph_tool: Optional[IGraphGeneratorTool] = None,
    ) -> None:
        self._storage = storage or build_file_storage_service()
        self._graph_tool = graph_tool

    async def process(self, context: PipelineContext) -> None:
        math_specs = context.analysis_results.get("math_visuals", {}).get("visualizations", [])
        tool = self._graph_tool or GraphGeneratorTool(storage=self._storage)
        for spec_dict in math_specs:
            try:
                spec = VisualizationSpec(**spec_dict)
                svg_str = spec.svg_content
                stored_url = spec.image_url
                if not svg_str:
                    tool_res = await tool.execute(spec)
                    svg_str = tool_res.svg_content
                    stored_url = tool_res.image_path
                    spec_dict["svg_content"] = svg_str
                    spec_dict["image_url"] = stored_url
                context.session.add(
                    Visualization(
                        paper_id=context.paper_id,
                        title=spec.title,
                        vis_type=spec.type,
                        is_conceptual=spec.is_conceptual,
                        spec=spec_dict,
                        image_url=stored_url,
                        svg_content=svg_str,
                    )
                )
            except Exception as vis_err:
                logger.warning(f"Failed to persist/render graph spec for paper {context.paper_id}: {vis_err}")

        await context.session.commit()


class PersistenceStage(IPipelineStage):
    """Persists Phase-1 profile-keyed analysis results and marks job COMPLETED for immediate reading."""

    async def process(self, context: PipelineContext) -> None:
        results = context.analysis_results
        comp_doc = results.get("comprehension_document", {})
        sec_count = results.get("section_count") or len(comp_doc.get("sections", []))

        analysis_result = AnalysisResult(
            paper_id=context.paper_id,
            profile_hash=results.get("profile_hash"),
            profile_snapshot=results.get("profile_snapshot", {}),
            section_count=sec_count,
            thinking_mode=results.get("thinking_mode", context.thinking_mode),
            model_used=results.get("model_used"),
            comprehension_document=comp_doc,
            section_overview=results.get("section_overview", {}),
            math_visuals=results.get("math_visuals", {}),
            related_research=results.get("related_research", {}),
            validation_status=results.get("validation_status", {}),
        )
        context.session.add(analysis_result)
        await context.session.flush()
        context.analysis_result_id = analysis_result.id

        if context.job:
            context.job.status = "COMPLETED"
            context.job.current_step = "Summary, Math Intuition & Future Work ready!"
            context.job.progress_percentage = 100.0
            context.job.completed_at = datetime.utcnow()

        await context.session.commit()
        logger.info(f"Completed PersistenceStage: Paper {context.paper_id} saved ({sec_count} sections).")