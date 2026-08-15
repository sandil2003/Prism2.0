from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.agents.base.base_agent import BaseAgent
from app.schemas.schemas import SectionOverviewOutput
from app.services.document_parser.pdf_parser import ParsedDocument

class SectionOverviewAgent(BaseAgent):
    """Section Overview Agent: Analyzes complete structure and produces high-level, easy-to-understand section breakdowns."""

    def __init__(self, db: Optional[AsyncSession] = None):
        super().__init__(name="SectionOverviewAgent", db=db)

    async def analyze(
        self,
        doc: ParsedDocument,
        relevant_chunk_texts: List[str],
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None
    ) -> SectionOverviewOutput:
        system_prompt = (
            "You are Prism's Section Overview Agent. Analyze the structure of the provided research paper.\n"
            "Produce a structured section breakdown that makes the paper understandable to non-experts without sacrificing technical accuracy.\n"
            "For every major section and subsection, provide: title, what it is about, main concepts, important ideas, why it matters, key takeaway, and simple terminology definitions."
        )

        sections_context = "\n\n".join([f"Section: {s.title}\n{s.content[:800]}" for s in doc.sections[:6]])
        chunks_context = "\n---\n".join(relevant_chunk_texts[:4])

        prompt = (
            f"Paper Title: {doc.title}\n"
            f"Abstract: {doc.abstract}\n\n"
            f"Section Structures:\n{sections_context}\n\n"
            f"Relevant Chunks:\n{chunks_context}\n\n"
            "Generate the SectionOverviewOutput structured JSON."
        )

        return await self.run_structured(
            prompt=prompt,
            response_model=SectionOverviewOutput,
            system_prompt=system_prompt,
            job_id=job_id,
            paper_id=paper_id
        )
