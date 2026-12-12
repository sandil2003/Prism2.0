from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base.base_agent import BaseAgent
from app.domain.value_objects import AgentRunTelemetry, ModelTier, ParsedDocument
from app.providers.llm.base import BaseLLMProvider
from app.providers.research.research_provider import ResearchProvider
from app.schemas.schemas import RelatedWorksGapsOutput


class RelatedWorksGapsAgent(BaseAgent):
    """Related Works & Gaps Agent (FAST model tier): identifies prior literature, gaps, and future work."""

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
        research_provider: Optional[ResearchProvider] = None,
    ) -> None:
        super().__init__(
            name="RelatedWorksGapsAgent",
            db=db,
            llm_provider=llm_provider,
            tier=ModelTier.FAST,
        )
        self._research_provider = research_provider or ResearchProvider()

    async def analyze(
        self,
        doc: ParsedDocument,
        relevant_chunks: List[str],
        extracted_citations: List[Dict[str, Any]],
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
        user_id: Optional[str] = None,
        thinking_mode: str = "off",
        persist_run: bool = True,
        telemetry_sink: Optional[List[AgentRunTelemetry]] = None,
    ) -> RelatedWorksGapsOutput:
        external_refs = await self._research_provider.search_semantic_scholar(doc.title, limit=3)

        system_prompt = (
            "You are Prism's Related Work & Research Gaps Agent.\n"
            "Identify key prior research cited in the paper, explain their contribution and differences.\n"
            "Separate research gaps into: 1. Author-Stated Gaps (explicitly mentioned by authors) and "
            "2. Prism-Inferred Gaps (inferred from limitations, assumptions, evaluation, dataset).\n"
            "Provide explicit reasoning for every Prism-Inferred Gap, and suggest concrete future research directions."
        )

        cit_text = "\n".join(
            f"{c.get('citation_key')}: {c.get('title')}"
            + (f" ({c['year']})" if c.get("year") else "")
            for c in extracted_citations[:25]
        ) or "No explicit citations pre-extracted."
        ext_text = "\n".join(
            f"- {r['title']} ({r.get('year', 'N/A')})" for r in external_refs
        ) or "No external literature fetched."
        chunks_context = "\n---\n".join(relevant_chunks[:4])

        prompt = (
            f"Paper Title: {doc.title}\n"
            f"Abstract: {doc.abstract}\n\n"
            f"Extracted Citations:\n{cit_text}\n\n"
            f"External Literature Context:\n{ext_text}\n\n"
            f"Discussion & Related Work Excerpts:\n{chunks_context}\n\n"
            "Generate the RelatedWorksGapsOutput structured JSON."
        )

        return await self.run_structured(
            prompt=prompt,
            response_model=RelatedWorksGapsOutput,
            system_prompt=system_prompt,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            thinking_mode=thinking_mode,
            persist_run=persist_run,
            telemetry_sink=telemetry_sink,
        )