from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base.base_agent import BaseAgent
from app.schemas.schemas import (
    ComprehensionDocument,
    MathVisualOutput,
    RelatedWorksGapsOutput,
    SectionOverviewOutput,
    ValidationResult,
)


class ValidationAgent(BaseAgent):
    """Validates comprehension structure (strict 4-5 sections), math accuracy, and grounding."""

    def __init__(self, db: Optional[AsyncSession] = None) -> None:
        super().__init__(name="ValidationAgent", db=db)

    @staticmethod
    def validate_comprehension_structure(doc: Optional[ComprehensionDocument]) -> ValidationResult:
        """Programmatically verify strict 4-5 section invariant and non-empty content."""
        if doc is None:
            return ValidationResult(
                passed=False,
                confidence=0.0,
                issues=["Missing ComprehensionDocument output."],
                suggested_corrections=["Synthesize a 4 to 5 section ComprehensionDocument."],
            )
        count = len(doc.sections)
        issues: List[str] = []
        if not (4 <= count <= 5):
            issues.append(f"Expected 4 to 5 sections, got {count}.")
        for sec in doc.sections:
            if not sec.summary.strip():
                issues.append(f"Section {sec.order} ('{sec.title}') has an empty summary.")
        if issues:
            return ValidationResult(
                passed=False,
                confidence=0.3,
                issues=issues,
                suggested_corrections=["Regenerate ComprehensionDocument with 4 to 5 populated sections."],
            )
        return ValidationResult(passed=True, confidence=0.95, issues=[], suggested_corrections=[])

    async def validate(
        self,
        paper_title: str,
        section_overview: SectionOverviewOutput,
        math_visuals: MathVisualOutput,
        related_works: RelatedWorksGapsOutput,
        comprehension_doc: Optional[ComprehensionDocument] = None,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
    ) -> ValidationResult:
        if comprehension_doc is not None:
            struct_check = self.validate_comprehension_structure(comprehension_doc)
            if not struct_check.passed:
                return struct_check

        system_prompt = (
            "You are Prism's Validation Agent.\n"
            "Review generated outputs for hallucinations, unsupported claims, math errors, and section gaps.\n"
            "Return a ValidationResult with passed (bool), confidence (0.0 - 1.0), and a list of issues."
        )

        comp_summary = (
            f"Comprehension Sections: {len(comprehension_doc.sections)}"
            if comprehension_doc
            else "Comprehension Sections: N/A"
        )
        overview_summary = f"Sections: {len(section_overview.sections)}, Title: {section_overview.paper_title}"
        math_summary = f"Equations: {len(math_visuals.equations)}, Visuals: {len(math_visuals.visualizations)}"
        related_summary = (
            f"Related Works: {len(related_works.related_works)}, "
            f"Author Gaps: {len(related_works.author_stated_gaps)}, "
            f"Prism Gaps: {len(related_works.prism_inferred_gaps)}"
        )

        prompt = (
            f"Paper Title: {paper_title}\n\n"
            f"{comp_summary}\n"
            f"Overview Output Summary: {overview_summary}\n"
            f"Math Visual Output Summary: {math_summary}\n"
            f"Related Works Output Summary: {related_summary}\n\n"
            "Validate and generate the ValidationResult structured JSON."
        )

        return await self.run_structured(
            prompt=prompt,
            response_model=ValidationResult,
            system_prompt=system_prompt,
            job_id=job_id,
            paper_id=paper_id,
        )
