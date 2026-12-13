import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Set, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.domain.value_objects import ParsedDocument
from app.schemas.schemas import (
    ComprehensionDocument,
    MathVisualOutput,
    RelatedWorksGapsOutput,
    SectionOverviewOutput,
    ValidationResult,
)


@dataclass(frozen=True)
class ValidationContext:
    """Immutable context supplied to deterministic Python validation rules."""

    comprehension_doc: Optional[ComprehensionDocument]
    parsed_doc: Optional[ParsedDocument] = None
    available_figure_ids: Optional[Set[str]] = None


@dataclass(frozen=True)
class RuleOutcome:
    """Immutable result produced by a single deterministic validation rule."""

    issues: List[str] = field(default_factory=list)
    corrections: List[str] = field(default_factory=list)
    penalty: float = 0.0
    hard_fail: bool = False


class IComprehensionValidationRule(ABC):
    """Strategy contract for deterministic Python validation rules (zero LLM calls)."""

    @abstractmethod
    def evaluate(self, ctx: ValidationContext) -> RuleOutcome:
        pass


class SectionStructureRule(IComprehensionValidationRule):
    """Verifies MIN_SUMMARY_SECTIONS..MAX_SUMMARY_SECTIONS (4..8) count, ordering, non-empty summaries, and takeaway."""

    def evaluate(self, ctx: ValidationContext) -> RuleOutcome:
        doc = ctx.comprehension_doc
        min_sections = settings.MIN_SUMMARY_SECTIONS
        max_sections = settings.MAX_SUMMARY_SECTIONS
        if doc is None:
            return RuleOutcome(
                issues=["Missing ComprehensionDocument output."],
                corrections=[f"Synthesize a Summary with {min_sections} to {max_sections} sections."],
                penalty=1.0,
                hard_fail=True,
            )

        issues: List[str] = []
        corrections: List[str] = []
        penalty = 0.0
        hard_fail = False

        count = len(doc.sections)
        if not (min_sections <= count <= max_sections):
            issues.append(f"Expected {min_sections} to {max_sections} sections, got {count}.")
            corrections.append(f"Regenerate Summary with between {min_sections} and {max_sections} sections.")
            penalty += 0.7
            hard_fail = True

        if not (doc.executive_takeaway or "").strip():
            issues.append("executive_takeaway is empty.")
            corrections.append("Provide a concise non-empty executive_takeaway.")
            penalty += 0.25
            hard_fail = True

        expected_orders = list(range(1, count + 1))
        actual_orders = [s.order for s in doc.sections]
        if actual_orders != expected_orders:
            issues.append(f"Section order values {actual_orders} are not sequential {expected_orders}.")
            corrections.append(f"Number section.order sequentially from 1 to {count}.")
            penalty += 0.15

        for sec in doc.sections:
            if not (sec.title or "").strip():
                issues.append(f"Section {sec.order} has an empty title.")
                corrections.append(f"Provide a clear title for section {sec.order}.")
                penalty += 0.2
                hard_fail = True
            if not (sec.summary or "").strip():
                issues.append(f"Section {sec.order} ('{sec.title}') has an empty summary.")
                corrections.append(f"Populate a substantive summary for section {sec.order}.")
                penalty += 0.4
                hard_fail = True

        return RuleOutcome(issues=issues, corrections=corrections, penalty=penalty, hard_fail=hard_fail)


class FigureReferenceRule(IComprehensionValidationRule):
    """Flags hallucinated figure_ids not present in extracted/filtered paper figures."""

    def evaluate(self, ctx: ValidationContext) -> RuleOutcome:
        doc = ctx.comprehension_doc
        if doc is None or ctx.available_figure_ids is None:
            return RuleOutcome()

        invalid_refs: List[str] = []
        for sec in doc.sections:
            for fid in sec.figure_ids:
                if fid not in ctx.available_figure_ids:
                    invalid_refs.append(fid)

        if not invalid_refs:
            return RuleOutcome()

        unique_bad = sorted(set(invalid_refs))
        allowed = sorted(ctx.available_figure_ids)
        allowed_hint = ", ".join(allowed) if allowed else "none (leave figure_ids empty)"
        return RuleOutcome(
            issues=[f"Hallucinated or unknown figure_id references: {', '.join(unique_bad)}."],
            corrections=[f"Only reference available figure_ids: {allowed_hint}."],
            penalty=min(0.45, 0.2 * len(unique_bad)),
            hard_fail=True,
        )


class SourcePageBoundsRule(IComprehensionValidationRule):
    """Checks that referenced source_pages fall within 1..page_count when multi-page metadata is known."""

    def evaluate(self, ctx: ValidationContext) -> RuleOutcome:
        doc = ctx.comprehension_doc
        parsed = ctx.parsed_doc
        if doc is None or parsed is None or parsed.page_count <= 1:
            return RuleOutcome()

        out_of_bounds: List[int] = []
        for sec in doc.sections:
            for p in sec.source_pages:
                if p < 1 or p > parsed.page_count:
                    out_of_bounds.append(p)

        if not out_of_bounds:
            return RuleOutcome()

        bad_sorted = sorted(set(out_of_bounds))
        return RuleOutcome(
            issues=[f"Out-of-range source_pages {bad_sorted} for {parsed.page_count}-page paper."],
            corrections=[f"Keep all source_pages within 1..{parsed.page_count}."],
            penalty=0.2,
            hard_fail=False,
        )


class LatexDelimiterRule(IComprehensionValidationRule):
    """Verifies balanced $$ / $ math delimiters and LaTeX \\begin/\\end blocks so KaTeX renders cleanly."""

    _BEGIN_RE = re.compile(r"\\begin\{([^}]+)\}")
    _END_RE = re.compile(r"\\end\{([^}]+)\}")

    @classmethod
    def check_text(cls, text: str) -> List[str]:
        if not text:
            return []
        problems: List[str] = []
        # Strip escaped dollar signs before counting delimiters
        cleaned = text.replace(r"\$", "")
        block_count = cleaned.count("$$")
        if block_count % 2 != 0:
            problems.append("Unbalanced '$$' display math delimiters")
        without_blocks = cleaned.replace("$$", "")
        inline_count = without_blocks.count("$")
        if inline_count % 2 != 0:
            problems.append("Unbalanced '$' inline math delimiters")

        begins = cls._BEGIN_RE.findall(text)
        ends = cls._END_RE.findall(text)
        if sorted(begins) != sorted(ends):
            problems.append(f"Mismatched LaTeX environments (begin={begins}, end={ends})")
        return problems

    def evaluate(self, ctx: ValidationContext) -> RuleOutcome:
        doc = ctx.comprehension_doc
        if doc is None:
            return RuleOutcome()

        issues: List[str] = []
        for err in self.check_text(doc.executive_takeaway):
            issues.append(f"executive_takeaway: {err}.")
        for sec in doc.sections:
            for err in self.check_text(sec.summary):
                issues.append(f"Section {sec.order} ('{sec.title}'): {err}.")

        if not issues:
            return RuleOutcome()

        return RuleOutcome(
            issues=issues,
            corrections=["Balance all '$', '$$', and '\\begin{...}/\\end{...}' LaTeX delimiters."],
            penalty=min(0.45, 0.2 * len(issues)),
            hard_fail=True,
        )


class SourceGroundingRule(IComprehensionValidationRule):
    """Lightweight lexical grounding heuristic verifying topical overlap with substantial source text."""

    _STOPWORDS = {
        "the", "and", "for", "that", "with", "this", "from", "are", "was", "were",
        "have", "has", "been", "into", "their", "which", "using", "paper", "model",
        "method", "results", "section", "approach", "data", "also", "such", "more",
    }

    @classmethod
    def _tokens(cls, text: str) -> Set[str]:
        words = re.findall(r"[a-zA-Z]{4,}", text.lower())
        return {w for w in words if w not in cls._STOPWORDS}

    def evaluate(self, ctx: ValidationContext) -> RuleOutcome:
        doc = ctx.comprehension_doc
        parsed = ctx.parsed_doc
        if doc is None or parsed is None:
            return RuleOutcome()

        source_text = f"{parsed.title} {parsed.abstract} {(parsed.markdown or parsed.raw_text)[:8000]}".strip()
        if len(source_text) < 250:
            return RuleOutcome()

        source_terms = self._tokens(source_text)
        if len(source_terms) < 10:
            return RuleOutcome()

        output_text = " ".join([doc.executive_takeaway] + [f"{s.title} {s.summary}" for s in doc.sections])
        output_terms = self._tokens(output_text)
        if not output_terms:
            return RuleOutcome(
                issues=["Synthesized comprehension text contains no meaningful domain terms."],
                corrections=["Ground each section summary in the paper's actual terminology and claims."],
                penalty=0.5,
                hard_fail=True,
            )

        overlap = len(source_terms & output_terms)
        ratio = overlap / max(1, min(len(source_terms), len(output_terms)))
        if overlap < 2 and ratio < 0.03:
            return RuleOutcome(
                issues=["Low lexical grounding against source paper content."],
                corrections=["Ground every section explicitly in the parsed paper's concepts, methods, and findings."],
                penalty=0.35,
                hard_fail=False,
            )
        return RuleOutcome()


class ValidationAgent:
    """
    100% deterministic Python validator enforcing Summary structure (1..MAX_SUMMARY_SECTIONS),
    figure-reference validity, source page bounds, LaTeX balance, and secondary output integrity.
    Performs ZERO LLM calls and repairs trivially fixable metadata issues deterministically.
    """

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        rules: Optional[Sequence[IComprehensionValidationRule]] = None,
    ) -> None:
        self._db = db
        self._rules: List[IComprehensionValidationRule] = list(
            rules
            if rules is not None
            else [
                SectionStructureRule(),
                FigureReferenceRule(),
                SourcePageBoundsRule(),
                LatexDelimiterRule(),
                SourceGroundingRule(),
            ]
        )

    @staticmethod
    def repair_comprehension(
        comprehension_doc: Optional[ComprehensionDocument],
        parsed_doc: Optional[ParsedDocument] = None,
        available_figure_ids: Optional[Set[str]] = None,
    ) -> Optional[ComprehensionDocument]:
        """
        Deterministically repair non-semantic metadata issues before validation so trivial LLM
        slips (hallucinated figure IDs, out-of-range source pages, non-sequential order) never
        waste an expensive LLM retry call.
        """
        if comprehension_doc is None:
            return None

        max_sections = settings.MAX_SUMMARY_SECTIONS
        max_page = parsed_doc.page_count if parsed_doc and parsed_doc.page_count > 0 else None
        repaired_sections = []

        for idx, sec in enumerate(comprehension_doc.sections[:max_sections], start=1):
            fig_ids = (
                [fid for fid in sec.figure_ids if fid in available_figure_ids]
                if available_figure_ids is not None
                else list(sec.figure_ids)
            )
            pages = (
                [p for p in sec.source_pages if 1 <= p <= max_page]
                if max_page is not None
                else list(sec.source_pages)
            )
            repaired_sections.append(
                sec.model_copy(
                    update={
                        "order": idx,
                        "figure_ids": fig_ids,
                        "source_pages": pages,
                    }
                )
            )

        return comprehension_doc.model_copy(update={"sections": repaired_sections})

    @staticmethod
    def validate_comprehension_structure(doc: Optional[ComprehensionDocument]) -> ValidationResult:
        """Programmatically verify 4..8 section invariant and non-empty content."""
        outcome = SectionStructureRule().evaluate(ValidationContext(comprehension_doc=doc))
        if outcome.hard_fail or outcome.issues:
            confidence = round(max(0.0, 1.0 - outcome.penalty), 2)
            return ValidationResult(
                passed=False,
                confidence=confidence,
                issues=outcome.issues,
                suggested_corrections=outcome.corrections,
            )
        return ValidationResult(passed=True, confidence=0.95, issues=[], suggested_corrections=[])

    def validate_comprehension(
        self,
        comprehension_doc: Optional[ComprehensionDocument],
        parsed_doc: Optional[ParsedDocument] = None,
        available_figure_ids: Optional[Set[str]] = None,
    ) -> ValidationResult:
        """Run all deterministic comprehension validation rules without any LLM invocation."""
        ctx = ValidationContext(
            comprehension_doc=comprehension_doc,
            parsed_doc=parsed_doc,
            available_figure_ids=available_figure_ids,
        )
        all_issues: List[str] = []
        all_corrections: List[str] = []
        total_penalty = 0.0
        hard_fail = False

        for rule in self._rules:
            res = rule.evaluate(ctx)
            all_issues.extend(res.issues)
            all_corrections.extend(res.corrections)
            total_penalty += res.penalty
            hard_fail = hard_fail or res.hard_fail

        confidence = round(max(0.0, min(1.0, 0.98 - total_penalty)), 2)
        passed = (not hard_fail) and confidence >= 0.6
        return ValidationResult(
            passed=passed,
            confidence=confidence,
            issues=all_issues,
            suggested_corrections=list(dict.fromkeys(all_corrections)),
        )

    def validate_secondary_outputs(
        self,
        math_visuals: Optional[MathVisualOutput] = None,
        related_works: Optional[RelatedWorksGapsOutput] = None,
    ) -> ValidationResult:
        """Deterministic Python sanity checks for Phase-2 math visuals and related-works outputs."""
        issues: List[str] = []
        corrections: List[str] = []
        penalty = 0.0

        if math_visuals is not None:
            for eq in math_visuals.equations:
                if not (eq.latex or "").strip():
                    issues.append(f"Equation '{eq.equation_number or eq.equation_id}' has empty LaTeX.")
                    penalty += 0.1
                for err in LatexDelimiterRule.check_text(eq.latex):
                    issues.append(f"Equation '{eq.equation_number or eq.equation_id}': {err}.")
                    corrections.append("Fix unbalanced LaTeX delimiters in equation analysis.")
                    penalty += 0.15
            for vis in math_visuals.visualizations:
                if vis.x_range and len(vis.x_range) == 2 and vis.x_range[0] >= vis.x_range[1]:
                    issues.append(f"Visualization '{vis.title}' has invalid x_range {vis.x_range}.")
                    corrections.append("Ensure x_range[0] < x_range[1] for plotted functions.")
                    penalty += 0.1

        if related_works is not None:
            for gap in list(related_works.author_stated_gaps) + list(related_works.prism_inferred_gaps):
                if not (gap.description or "").strip():
                    issues.append(f"Research gap '{gap.title}' has an empty description.")
                    penalty += 0.1

        confidence = round(max(0.0, min(1.0, 0.98 - penalty)), 2)
        return ValidationResult(
            passed=confidence >= 0.6,
            confidence=confidence,
            issues=issues,
            suggested_corrections=list(dict.fromkeys(corrections)),
        )

    async def validate(
        self,
        paper_title: str,
        section_overview: Optional[SectionOverviewOutput] = None,
        math_visuals: Optional[MathVisualOutput] = None,
        related_works: Optional[RelatedWorksGapsOutput] = None,
        comprehension_doc: Optional[ComprehensionDocument] = None,
        parsed_doc: Optional[ParsedDocument] = None,
        available_figure_ids: Optional[Set[str]] = None,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
    ) -> ValidationResult:
        """
        Async-compatible facade executing deterministic Python checks only (zero LLM calls).
        """
        comp_res = self.validate_comprehension(
            comprehension_doc=comprehension_doc,
            parsed_doc=parsed_doc,
            available_figure_ids=available_figure_ids,
        )
        sec_res = self.validate_secondary_outputs(
            math_visuals=math_visuals,
            related_works=related_works,
        )
        combined_issues = comp_res.issues + sec_res.issues
        combined_corrections = list(dict.fromkeys(comp_res.suggested_corrections + sec_res.suggested_corrections))
        confidence = round(min(comp_res.confidence, sec_res.confidence), 2)
        return ValidationResult(
            passed=comp_res.passed and sec_res.passed,
            confidence=confidence,
            issues=combined_issues,
            suggested_corrections=combined_corrections,
        )