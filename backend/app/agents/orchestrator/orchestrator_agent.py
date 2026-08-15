import asyncio
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.logging import logger
from app.services.document_parser.pdf_parser import ParsedDocument
from app.services.retrieval.vector_retriever import VectorRetriever
from app.agents.overview.overview_agent import SectionOverviewAgent
from app.agents.mathematics.math_agent import MathVisualAgent
from app.agents.related_works.related_works_agent import RelatedWorksGapsAgent
from app.agents.validator.validation_agent import ValidationAgent
from app.schemas.schemas import SectionOverviewOutput, MathVisualOutput, RelatedWorksGapsOutput, ValidationResult

class OrchestratorAgent:
    """Orchestrator Agent: Routes tasks, selects targeted chunks, and coordinates parallel execution of specialized agents."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.retriever = VectorRetriever(db)
        self.overview_agent = SectionOverviewAgent(db)
        self.math_agent = MathVisualAgent(db)
        self.related_agent = RelatedWorksGapsAgent(db)
        self.validator = ValidationAgent(db)

    async def orchestrate_analysis(
        self,
        paper_id: str,
        doc: ParsedDocument,
        job_id: Optional[str] = None,
        update_progress_callback: Optional[Any] = None
    ) -> Dict[str, Any]:
        logger.info(f"Orchestrator starting analysis for paper {paper_id}")

        if update_progress_callback:
            await update_progress_callback("UNDERSTANDING", "Retrieving targeted section context...", 35.0)

        # 1. Retrieve targeted chunk contexts in parallel for each agent
        overview_chunks_task = self.retriever.retrieve_relevant_chunks(
            paper_id, query="introduction method summary structure overview", top_k=4
        )
        math_chunks_task = self.retriever.retrieve_relevant_chunks(
            paper_id, query="equation formula algorithm mathematical loss objective function model", top_k=4
        )
        related_chunks_task = self.retriever.retrieve_relevant_chunks(
            paper_id, query="related work prior research limitations future work discussion", top_k=4
        )

        overview_chunks, math_chunks, related_chunks = await asyncio.gather(
            overview_chunks_task, math_chunks_task, related_chunks_task
        )

        overview_texts = [c.content for c in overview_chunks]
        math_texts = [c.content for c in math_chunks]
        related_texts = [c.content for c in related_chunks]

        if update_progress_callback:
            await update_progress_callback("MATHEMATICS", "Executing Section Overview, Math, and Related Works Agents concurrently...", 50.0)

        # 2. Run independent specialized agents concurrently!
        logger.info("Spawning parallel execution for Overview, Math, and Related Works agents...")
        
        overview_task = self.overview_agent.analyze(
            doc, overview_texts, job_id=job_id, paper_id=paper_id
        )
        math_task = self.math_agent.analyze(
            doc, math_texts, doc.equations, job_id=job_id, paper_id=paper_id
        )
        related_task = self.related_agent.analyze(
            doc, related_texts, doc.citations, job_id=job_id, paper_id=paper_id
        )

        overview_res, math_res, related_res = await asyncio.gather(
            overview_task, math_task, related_task
        )

        if update_progress_callback:
            await update_progress_callback("VALIDATING", "Validating generated analysis outputs...", 85.0)

        # 3. Validation Agent check
        logger.info("Executing Validation Agent...")
        validation_res: ValidationResult = await self.validator.validate(
            doc.title, overview_res, math_res, related_res, job_id=job_id, paper_id=paper_id
        )

        # If serious issues were flagged, attempt single agent retry (resilience mechanism)
        if not validation_res.passed and validation_res.confidence < 0.6:
            logger.warning(f"Validation confidence low ({validation_res.confidence}). Retrying Overview Agent...")
            overview_res = await self.overview_agent.analyze(
                doc, overview_texts, job_id=job_id, paper_id=paper_id
            )

        if update_progress_callback:
            await update_progress_callback("COMPLETED", "Analysis completed successfully!", 100.0)

        return {
            "section_overview": overview_res.model_dump(),
            "math_visuals": math_res.model_dump(),
            "related_research": related_res.model_dump(),
            "validation_status": validation_res.model_dump()
        }
