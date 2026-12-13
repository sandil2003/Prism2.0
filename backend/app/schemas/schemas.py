from typing import List, Dict, Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator
from datetime import datetime


# --- Section Overview Schemas ---
class TerminologyItem(BaseModel):
    term: str
    simple_explanation: str


class SectionAnalysis(BaseModel):
    section_number: Optional[str] = None
    title: str
    what_section_is_about: str
    main_concepts: List[str] = Field(default_factory=list)
    important_ideas: List[str] = Field(default_factory=list)
    why_section_matters: str
    key_takeaway: str
    important_terminology: List[TerminologyItem] = Field(default_factory=list)
    subsections: List['SectionAnalysis'] = Field(default_factory=list)


SectionAnalysis.model_rebuild()


class SectionOverviewOutput(BaseModel):
    paper_title: str
    high_level_summary: str
    sections: List[SectionAnalysis] = Field(default_factory=list)


# --- Mathematical & Visual Schemas ---
class VariableDefinition(BaseModel):
    symbol: str
    meaning: str
    role_or_impact: str


class EquationAnalysis(BaseModel):
    equation_id: Optional[str] = None
    equation_number: Optional[str] = None
    latex: str
    meaning: str
    variables: List[VariableDefinition] = Field(default_factory=list)
    what_it_calculates: str
    why_used: str
    mathematical_intuition: str
    parameter_effects: str
    methodology_connection: str


class VisualizationSpec(BaseModel):
    id: Optional[str] = None
    type: str = Field(description="function, probability_distribution, data_flow, conceptual, model_performance")
    title: str
    expression: Optional[str] = Field(default=None, description="e.g. 1 / (1 + exp(-x)) or -x * log(x)")
    x_range: Optional[List[float]] = Field(default=[-10.0, 10.0])
    x_label: Optional[str] = "x"
    y_label: Optional[str] = "f(x)"
    description: str
    is_conceptual: bool = False
    nodes_and_edges: Optional[Dict[str, Any]] = None  # for flowcharts / conceptual diagrams
    svg_content: Optional[str] = None
    image_url: Optional[str] = None


class MathVisualOutput(BaseModel):
    equations: List[EquationAnalysis] = Field(default_factory=list)
    visualizations: List[VisualizationSpec] = Field(default_factory=list)
    overall_mathematical_intuition: str


# --- Related Work & Gaps Schemas ---
class RelatedWorkItem(BaseModel):
    title: str
    authors: List[str] = Field(default_factory=list)
    year: Optional[int] = None
    research_problem: str
    main_contribution: str
    relationship_to_current_paper: str
    how_current_paper_differs: str
    is_explicitly_mentioned: bool = True


class ResearchGap(BaseModel):
    gap_type: str = Field(description="'Author-Stated Gaps' or 'Prism-Inferred Gaps'")
    category: str = Field(description="Limitations, Methodology, Dataset, Evaluation, Assumptions, Generalizability, Computational")
    title: str
    description: str
    reasoning: str = Field(description="Why Prism considers this a potential research gap")


class FutureDirection(BaseModel):
    title: str
    description: str
    potential_impact: str
    target_gap: str
    connection_to_paper: Optional[str] = None
    proposed_research_question: Optional[str] = None
    suggested_approach: Optional[str] = None
    potential_contribution: Optional[str] = None
    supporting_evidence: Optional[str] = None
    confidence_level: Optional[str] = "AI-generated research hypothesis"  # "Directly suggested by authors", "Strongly supported by later literature", "AI-generated research hypothesis"
    source_type: Optional[str] = "inferred"  # "author_stated", "inferred", "external_literature"


class RelatedWorksGapsOutput(BaseModel):
    related_works: List[RelatedWorkItem] = Field(default_factory=list)
    author_stated_gaps: List[ResearchGap] = Field(default_factory=list)
    prism_inferred_gaps: List[ResearchGap] = Field(default_factory=list)
    future_directions: List[FutureDirection] = Field(default_factory=list)


# --- Validation Schema ---
class ValidationResult(BaseModel):
    passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    issues: List[str] = Field(default_factory=list)
    suggested_corrections: List[str] = Field(default_factory=list)


# --- API Endpoint Response Schemas ---
class CitationResponse(BaseModel):
    id: str
    paper_id: str
    citation_key: Optional[str] = None
    title: str
    authors: List[str] = Field(default_factory=list)
    year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    raw_reference: Optional[str] = None
    citation_context: Optional[str] = None


class PaperResponse(BaseModel):
    id: str
    title: str
    authors: List[str]
    abstract: Optional[str] = None
    file_size_bytes: int
    page_count: int
    publication_year: Optional[int] = None
    doi: Optional[str] = None
    venue: Optional[str] = None
    folder_id: Optional[str] = None
    source_type: str = "UPLOAD"
    ocr_applied: bool = False
    status: Optional[str] = "COMPLETED"
    progress_percentage: Optional[float] = 100.0
    created_at: datetime


class PaperMetadataUpdate(BaseModel):
    title: Optional[str] = None
    authors: Optional[List[str]] = None
    abstract: Optional[str] = None
    publication_year: Optional[int] = None
    doi: Optional[str] = None
    venue: Optional[str] = None


class PaperImportRequest(BaseModel):
    source: str = Field(..., min_length=3, max_length=500)  # arXiv ID/URL or DOI
    folder_id: Optional[str] = None


class PresignedUploadUrlRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    content_type: str = "application/pdf"
    file_size_bytes: int = Field(..., ge=1)


class PresignedUploadUrlResponse(BaseModel):
    upload_url: str
    object_key: str
    expires_in_seconds: int


class ConfirmUploadRequest(BaseModel):
    object_key: str = Field(..., min_length=3, max_length=512)
    filename: str = Field(..., min_length=1, max_length=255)
    folder_id: Optional[str] = None


class PaperSectionResponse(BaseModel):
    id: str
    section_number: Optional[str] = None
    title: str
    level: int
    order_index: int
    start_page: int
    end_page: int
    raw_content: str


class FigureResponse(BaseModel):
    id: str
    figure_number: Optional[str] = None
    caption: Optional[str] = None
    image_path: Optional[str] = None
    width_px: int = 0
    height_px: int = 0
    sent_to_llm: bool = False
    page_number: int = 1
    figure_type: str = "figure"


class ComprehensionSection(BaseModel):
    order: int = Field(..., ge=1, le=8)
    title: str = Field(description="Clear, paper-faithful section heading reflecting the paper's actual flow.")
    summary: str = Field(
        description=(
            "Detailed, comprehensive multi-paragraph Markdown explanation (2-4 thorough paragraphs, "
            "~200-350 words). Explain what the paper does, WHY the design works, concrete mechanisms, "
            "experimental setups/metrics/numbers, and intuitive analogies calibrated to the reader profile. "
            "Use Markdown sub-bullets or bold lead-ins and balanced LaTeX ($...$ / $$...$$) where helpful."
        )
    )
    key_points: List[str] = Field(
        default_factory=list,
        description="4-6 concrete, information-rich bullet takeaways including specific methods, numbers, or design trade-offs.",
    )
    figure_ids: List[str] = Field(default_factory=list)
    terminology: List[TerminologyItem] = Field(
        default_factory=list,
        description="Key technical terms introduced in this section with clear, profile-appropriate explanations.",
    )
    source_pages: List[int] = Field(default_factory=list)


class ComprehensionDocument(BaseModel):
    paper_title: str
    executive_takeaway: str = Field(
        description="Thorough 3-5 sentence synthesis capturing the problem, core method, main empirical result, and broader significance."
    )
    sections: List[ComprehensionSection]

    @field_validator("sections")
    @classmethod
    def enforce_section_bounds(cls, value: List[ComprehensionSection]) -> List[ComprehensionSection]:
        if not (1 <= len(value) <= 8):
            raise ValueError(
                f"ComprehensionDocument must contain between 1 and 8 sections, got {len(value)}"
            )
        return value


# --- Planner & Unified Synthesis Schemas (2-Call Architecture) ---
class PlannedSection(BaseModel):
    order: int = Field(..., ge=1, le=8)
    title: str
    objective: str = Field(
        description="Detailed guidance naming the exact mechanisms, datasets, results, figures, and intuitive analogies to unpack."
    )
    source_section_hints: List[str] = Field(default_factory=list)


class ExecutionPlan(BaseModel):
    pedagogical_strategy: str
    planned_sections: List[PlannedSection]
    academic_search_queries: List[str] = Field(default_factory=list)
    web_concept_queries: List[str] = Field(default_factory=list)
    focus_section_titles: List[str] = Field(default_factory=list)
    key_equations_to_explain: List[str] = Field(default_factory=list)
    math_depth_guidance: str = ""
    gap_analysis_focus: List[str] = Field(default_factory=list)

    @field_validator("planned_sections")
    @classmethod
    def enforce_planned_section_bounds(cls, value: List[PlannedSection]) -> List[PlannedSection]:
        if not (1 <= len(value) <= 8):
            raise ValueError(
                f"ExecutionPlan must propose between 1 and 8 sections, got {len(value)}"
            )
        return value


class UnifiedAnalysisOutput(BaseModel):
    comprehension_document: ComprehensionDocument
    math_visuals: MathVisualOutput
    related_research: RelatedWorksGapsOutput


class AnalysisJobResponse(BaseModel):
    id: str
    paper_id: str
    status: str
    current_step: str
    progress_percentage: float
    error_message: Optional[str] = None
    started_at: datetime
    completed_at: Optional[datetime] = None


class FullAnalysisResultResponse(BaseModel):
    paper_id: str
    title: str
    comprehension_document: Optional[ComprehensionDocument] = None
    section_count: int = 5
    profile_hash: Optional[str] = None
    profile_mismatch: bool = False
    thinking_mode: str = "off"
    model_used: Optional[str] = None
    figures: List[FigureResponse] = Field(default_factory=list)
    section_overview: SectionOverviewOutput
    math_visuals: MathVisualOutput
    related_research: RelatedWorksGapsOutput
    validation_status: ValidationResult
    created_at: datetime


class RegenerationResponse(BaseModel):
    """Response for profile-aware comprehension regeneration (instant cache hit or async job)."""

    status: Literal["CACHED", "QUEUED"]
    paper_id: str
    profile_hash: str
    job_id: Optional[str] = None
    job: Optional[AnalysisJobResponse] = None
    result: Optional[FullAnalysisResultResponse] = None


# --- Auth & User Schemas ---
class UserCreate(BaseModel):
    name: str
    email: str
    password: str
    affiliation: Optional[str] = None
    primary_field: Optional[str] = None
    newsletter_subscribed: Optional[bool] = True


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: str
    name: Optional[str] = None
    email: str
    affiliation: Optional[str] = None
    primary_field: Optional[str] = None
    newsletter_subscribed: bool = True
    created_at: datetime


class AuthResponse(BaseModel):
    user: UserResponse
    access_token: str
    token_type: str = "bearer"

