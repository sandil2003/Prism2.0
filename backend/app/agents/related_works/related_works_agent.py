from typing import List, Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.agents.base.base_agent import BaseAgent
from app.schemas.schemas import RelatedWorksGapsOutput
from app.providers.research.research_provider import ResearchProvider
from app.services.document_parser.pdf_parser import ParsedDocument

class RelatedWorksGapsAgent(BaseAgent):
    """Related Works & Gaps Agent: Identifies prior literature, differentiates explicit vs inferred gaps, generates future directions."""

    def __init__(self, db: Optional[AsyncSession] = None):
        super().__init__(name="RelatedWorksGapsAgent", db=db)
        self.research_provider = ResearchProvider()

    async def analyze(
        self,
        doc: ParsedDocument,
        relevant_chunks: List[str],
        extracted_citations: List[Dict[str, Any]],
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None
    ) -> RelatedWorksGapsOutput:
        # Search research API for external context on title
        external_refs = await self.research_provider.search_semantic_scholar(doc.title, limit=3)

        system_prompt = (
            "You are Prism's Related Work & Research Gaps Agent.\n"
            "Identify key prior research cited in the paper, explain their contribution and differences.\n"
            "Separate research gaps into: 1. Author-Stated Gaps (explicitly mentioned by authors) and 2. Prism-Inferred Gaps (inferred from limitations, assumptions, evaluation, dataset).\n"
            "Provide explicit reasoning for every Prism-Inferred Gap, and suggest concrete future research directions."
        )

        cit_text = "\n".join([f"{c.get('citation_key')}: {c.get('title')}" for c in extracted_citations[:6]])
        ext_text = "\n".join([f"- {r['title']} ({r.get('year', 'N/A')})" for r in external_refs])
        chunks_context = "\n---\n".join(relevant_chunks[:4])

        prompt = (
            f"Paper Title: {doc.title}\n"
            f"Abstract: {doc.abstract}\n\n"
            f"Extracted Citations:\n{cit_text}\n\n"
            f"External Literature Context:\n{ext_text}\n\n"
            f"Discussion & Related Work Chunks:\n{chunks_context}\n\n"
            "Generate the RelatedWorksGapsOutput structured JSON."
        )

        return await self.run_structured(
            prompt=prompt,
            response_model=RelatedWorksGapsOutput,
            system_prompt=system_prompt,
            job_id=job_id,
            paper_id=paper_id
        )
