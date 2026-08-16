from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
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
class PaperResponse(BaseModel):
    id: str
    title: str
    authors: List[str]
    abstract: Optional[str]
    file_size_bytes: int
    page_count: int
    created_at: datetime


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
    section_overview: SectionOverviewOutput
    math_visuals: MathVisualOutput
    related_research: RelatedWorksGapsOutput
    validation_status: ValidationResult
    created_at: datetime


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

