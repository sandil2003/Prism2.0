from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.agents.base.base_agent import BaseAgent
from app.schemas.schemas import ValidationResult, SectionOverviewOutput, MathVisualOutput, RelatedWorksGapsOutput

class ValidationAgent(BaseAgent):
    """Validation Agent: Checks generated analysis outputs for hallucinations, missing sections, and mathematical errors."""

    def __init__(self, db: Optional[AsyncSession] = None):
        super().__init__(name="ValidationAgent", db=db)

    async def validate(
        self,
        paper_title: str,
        section_overview: SectionOverviewOutput,
        math_visuals: MathVisualOutput,
        related_works: RelatedWorksGapsOutput,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None
    ) -> ValidationResult:
        system_prompt = (
            "You are Prism's Validation Agent.\n"
            "Review the generated outputs for hallucinations, unsupported claims, incorrect math explanations, missing sections, and citation errors.\n"
            "Return a ValidationResult with passed (bool), confidence (0.0 - 1.0), and a list of issues."
        )

        overview_summary = f"Sections: {len(section_overview.sections)}, Title: {section_overview.paper_title}"
        math_summary = f"Equations: {len(math_visuals.equations)}, Visuals: {len(math_visuals.visualizations)}"
        related_summary = f"Related Works: {len(related_works.related_works)}, Author Gaps: {len(related_works.author_stated_gaps)}, Prism Gaps: {len(related_works.prism_inferred_gaps)}"

        prompt = (
            f"Paper Title: {paper_title}\n\n"
            f"Overview Output Summary:\n{overview_summary}\n\n"
            f"Math Visual Output Summary:\n{math_summary}\n\n"
            f"Related Works Output Summary:\n{related_summary}\n\n"
            "Validate and generate the ValidationResult structured JSON."
        )

        return await self.run_structured(
            prompt=prompt,
            response_model=ValidationResult,
            system_prompt=system_prompt,
            job_id=job_id,
            paper_id=paper_id
        )
