import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.database.models.models import Paper, AnalysisJob, AnalysisResult, Equation, Citation, Visualization
from app.services.document_parser.pdf_parser import PDFParser
from app.services.chunking.smart_chunker import SmartChunker
from app.services.embeddings.embedding_service import EmbeddingService
from app.services.visualization.graph_generator import GraphGenerator
from app.agents.orchestrator.orchestrator_agent import OrchestratorAgent
from app.schemas.schemas import VisualizationSpec
from app.core.logging import logger

class PipelineWorker:
    """Async Pipeline Worker managing state transitions and end-to-end processing of research papers."""

    @staticmethod
    async def process_analysis_job(job_id: str, db: AsyncSession):
        stmt = select(AnalysisJob).where(AnalysisJob.id == job_id)
        res = await db.execute(stmt)
        job = res.scalar_one_or_none()

        if not job:
            logger.error(f"Job {job_id} not found.")
            return

        paper_stmt = select(Paper).where(Paper.id == job.paper_id)
        p_res = await db.execute(paper_stmt)
        paper = p_res.scalar_one_or_none()

        if not paper:
            job.status = "FAILED"
            job.error_message = "Associated paper record not found."
            await db.commit()
            return

        async def update_status(status: str, step: str, progress: float):
            job.status = status
            job.current_step = step
            job.progress_percentage = progress
            await db.commit()

        try:
            # 1. PARSING
            await update_status("PARSING", "Parsing PDF structure & equations...", 15.0)
            doc = PDFParser.parse_pdf(paper.file_path)

            paper.title = doc.title
            paper.authors = doc.authors
            paper.abstract = doc.abstract
            paper.page_count = doc.page_count
            await db.commit()

            # Store equations
            for eq in doc.equations:
                db_eq = Equation(
                    paper_id=paper.id,
                    equation_number=eq.get("equation_number"),
                    raw_text=eq.get("raw_text"),
                    latex=eq.get("latex"),
                    page_number=eq.get("page_number", 1)
                )
                db.add(db_eq)

            # Store citations
            for cit in doc.citations:
                db_cit = Citation(
                    paper_id=paper.id,
                    citation_key=cit.get("citation_key"),
                    title=cit.get("title"),
                    raw_reference=cit.get("raw_reference")
                )
                db.add(db_cit)
            await db.commit()

            # 2. CHUNKING
            await update_status("CHUNKING", "Performing section-aware smart chunking...", 25.0)
            chunks = SmartChunker.chunk_document(doc)

            # 3. EMBEDDING
            await update_status("EMBEDDING", "Generating & storing chunk embeddings...", 35.0)
            embedding_service = EmbeddingService(db)
            await embedding_service.embed_and_store_chunks(paper.id, chunks)

            # 4. ANALYZING & VALIDATING via OrchestratorAgent
            orchestrator = OrchestratorAgent(db)
            results_dict = await orchestrator.orchestrate_analysis(
                paper_id=paper.id,
                doc=doc,
                job_id=job.id,
                update_progress_callback=update_status
            )

            # 5. Render Visualization Graphs from specs
            math_specs = results_dict.get("math_visuals", {}).get("visualizations", [])
            for spec_dict in math_specs:
                try:
                    spec = VisualizationSpec(**spec_dict)
                    file_path, svg_str = GraphGenerator.render_visualization(spec)
                    db_vis = Visualization(
                        paper_id=paper.id,
                        title=spec.title,
                        vis_type=spec.type,
                        is_conceptual=spec.is_conceptual,
                        spec=spec_dict,
                        image_url=file_path,
                        svg_content=svg_str
                    )
                    db.add(db_vis)
                except Exception as vis_err:
                    logger.warning(f"Failed to render graph spec: {vis_err}")

            # 6. Store Final Results
            analysis_result = AnalysisResult(
                paper_id=paper.id,
                section_overview=results_dict.get("section_overview", {}),
                math_visuals=results_dict.get("math_visuals", {}),
                related_research=results_dict.get("related_research", {}),
                validation_status=results_dict.get("validation_status", {})
            )
            db.add(analysis_result)

            job.status = "COMPLETED"
            job.current_step = "Analysis completed!"
            job.progress_percentage = 100.0
            job.completed_at = datetime.datetime.utcnow()
            await db.commit()

            logger.info(f"Pipeline job {job.id} completed successfully for paper {paper.id}")

        except Exception as e:
            logger.error(f"Pipeline job {job.id} failed: {e}", exc_info=True)
            job.status = "FAILED"
            job.error_message = str(e)
            await db.commit()
