import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class ModelTier(str, Enum):
    """Logical model routing tiers separating reasoning synthesis from fast extraction."""

    PRIMARY = "primary"
    FAST = "fast"


class LLMProviderType(str, Enum):
    """Supported user-configurable LLM providers for BYOK inference."""

    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


@dataclass(frozen=True)
class ProviderCatalogEntry:
    """Immutable metadata describing a supported BYOK LLM provider and model presets."""

    provider: LLMProviderType
    display_name: str
    default_model: str
    default_fast_model: str
    recommended_models: Tuple[str, ...]


PROVIDER_CATALOG: Dict[str, ProviderCatalogEntry] = {
    LLMProviderType.GEMINI.value: ProviderCatalogEntry(
        provider=LLMProviderType.GEMINI,
        display_name="Google Gemini",
        default_model="gemini-2.5-flash",
        default_fast_model="gemini-2.5-flash",
        recommended_models=("gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"),
    ),
    LLMProviderType.OPENAI.value: ProviderCatalogEntry(
        provider=LLMProviderType.OPENAI,
        display_name="OpenAI",
        default_model="gpt-4o-mini",
        default_fast_model="gpt-4o-mini",
        recommended_models=("gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1"),
    ),
    LLMProviderType.ANTHROPIC.value: ProviderCatalogEntry(
        provider=LLMProviderType.ANTHROPIC,
        display_name="Anthropic",
        default_model="claude-sonnet-4-20250514",
        default_fast_model="claude-3-5-haiku-latest",
        recommended_models=(
            "claude-sonnet-4-20250514",
            "claude-3-7-sonnet-latest",
            "claude-3-5-haiku-latest",
        ),
    ),
}


@dataclass(frozen=True)
class ResolvedLLMConfig:
    """Immutable resolved LLM provider configuration for a pipeline or regeneration job."""

    provider: str
    model: str
    fast_model: str
    api_key: Optional[str] = field(default=None, repr=False)
    is_user_key: bool = False
    key_id: Optional[str] = None
    strict_errors: bool = False

    def resolve_for_tier(self, tier: ModelTier) -> Tuple[str, str, Optional[str]]:
        """Return (provider, model, api_key) for the requested execution tier."""
        chosen_model = self.fast_model if tier == ModelTier.FAST else self.model
        return self.provider, chosen_model, self.api_key


@dataclass(frozen=True)
class TokenUsage:
    """Immutable token accounting record captured from LLM provider metadata."""

    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    total_tokens: int = 0
    is_estimated: bool = False

    def __post_init__(self) -> None:
        if self.total_tokens == 0 and (self.input_tokens or self.output_tokens or self.thinking_tokens):
            object.__setattr__(
                self,
                "total_tokens",
                self.input_tokens + self.output_tokens + self.thinking_tokens,
            )

    @property
    def billable_output_tokens(self) -> int:
        """Total generated output tokens including reasoning/thinking tokens."""
        return self.output_tokens + self.thinking_tokens


@dataclass(frozen=True)
class AgentRunTelemetry:
    """Immutable execution telemetry returned by an agent for safe batch DB persistence."""

    agent_name: str
    model_name: str
    thinking_mode: str
    usage: TokenUsage
    latency_seconds: float
    status: str = "COMPLETED"
    error_log: Optional[str] = None
    retry_count: int = 0
    job_id: Optional[str] = None
    paper_id: Optional[str] = None
    user_id: Optional[str] = None


class UsageWindow(str, Enum):
    """Supported rolling and historical time windows for token usage and RPM aggregation."""

    FIFTEEN_MINUTES = "15m"
    ONE_HOUR = "1h"
    TWENTY_FOUR_HOURS = "24h"
    SEVEN_DAYS = "7d"
    ALL_TIME = "all"

    def cutoff_utc(self, now: datetime) -> Optional[datetime]:
        """Return the naive UTC lower-bound timestamp for this window, or None for all time."""
        deltas = {
            UsageWindow.FIFTEEN_MINUTES: timedelta(minutes=15),
            UsageWindow.ONE_HOUR: timedelta(hours=1),
            UsageWindow.TWENTY_FOUR_HOURS: timedelta(hours=24),
            UsageWindow.SEVEN_DAYS: timedelta(days=7),
        }
        delta = deltas.get(self)
        return (now - delta) if delta is not None else None


@dataclass(frozen=True)
class RpmBucketVO:
    """Immutable 1-minute aggregation bucket for RPM and token activity."""

    minute_utc: str
    requests: int
    tokens: int


@dataclass(frozen=True)
class Chunk:
    """Immutable value object representing a processed semantic chunk of a paper."""

    chunk_index: int
    section_title: str
    content: str
    token_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.chunk_index < 0:
            raise ValueError("chunk_index must be non-negative")
        if not self.content:
            raise ValueError("content cannot be empty")
        if self.token_count == 0 and self.content:
            object.__setattr__(self, "token_count", len(self.content.split()))


@dataclass(frozen=True)
class ParsedSection:
    """Immutable value object representing a parsed structural section of a document."""

    section_number: Optional[str]
    title: str
    start_page: int
    end_page: int
    content: str
    level: int = 1
    subsections: List["ParsedSection"] = field(default_factory=list)


@dataclass(frozen=True)
class ExtractedFigure:
    """Raw cropped figure extracted during Docling parsing before filtering."""

    figure_number: str
    caption: str
    image_bytes: bytes
    width_px: int
    height_px: int
    page_number: int = 1
    figure_type: str = "figure"


@dataclass(frozen=True)
class ImagePayload:
    """Filtered and resized image ready to attach to a multimodal LLM request."""

    figure_id: str
    caption: str
    mime_type: str
    data_bytes: bytes
    width_px: int
    height_px: int


@dataclass(frozen=True)
class ExtractedCitation:
    """Immutable value object representing a parsed bibliographic citation."""

    citation_key: str
    title: str
    authors: Tuple[str, ...] = ()
    year: Optional[int] = None
    venue: Optional[str] = None
    doi: Optional[str] = None
    url: Optional[str] = None
    raw_reference: str = ""
    citation_context: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize into a dictionary compatible with ParsedDocument.citations."""
        return {
            "citation_key": self.citation_key,
            "title": self.title,
            "authors": list(self.authors),
            "year": self.year,
            "venue": self.venue,
            "doi": self.doi,
            "url": self.url,
            "raw_reference": self.raw_reference,
            "citation_context": self.citation_context,
        }


@dataclass(frozen=True)
class ParsedDocument:
    """Immutable value object representing a completely parsed academic paper."""

    title: str
    authors: List[str]
    abstract: str
    page_count: int
    sections: List[ParsedSection]
    raw_text: str
    equations: List[Dict[str, Any]] = field(default_factory=list)
    citations: List[Dict[str, Any]] = field(default_factory=list)
    markdown: str = ""
    figures: List[ExtractedFigure] = field(default_factory=list)
    ocr_applied: bool = False


@dataclass(frozen=True)
class JobProgress:
    """Immutable value object capturing an asynchronous job's progress snapshot."""

    status: str
    current_step: str
    progress_percentage: float
    error_message: Optional[str] = None


@dataclass(frozen=True)
class BackgroundProfileVO:
    """Immutable user background profile used for deterministic prompt calibration and caching."""

    academic_level: str = "Undergraduate"
    domain_familiarity: str = "Beginner"
    math_comfort_level: str = "Conceptual"
    preferred_explanation_style: str = "Intuitive"
    primary_field: Optional[str] = None

    def profile_hash(self) -> str:
        """Compute deterministic SHA-256 cache key across explanation-affecting attributes."""
        canonical = "|".join([
            self.academic_level.strip().lower(),
            self.domain_familiarity.strip().lower(),
            self.math_comfort_level.strip().lower(),
            self.preferred_explanation_style.strip().lower(),
        ])
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]

    def to_prompt_directives(self) -> str:
        """Translate profile dimensions into concrete behavioral calibration directives for LLMs."""
        level_key = self.academic_level.strip().lower()
        if any(k in level_key for k in ("high school", "undergraduate", "beginner")):
            level_guidance = (
                "Define every domain-specific term inline when first introduced, walk through mechanisms "
                "step-by-step using concrete everyday/visual analogies, and explain prerequisite intuition "
                "before presenting equations. Never shorten or oversimplify depth—be MORE thorough."
            )
        elif any(k in level_key for k in ("phd", "doctor", "postdoc", "professor", "researcher", "expert")):
            level_guidance = (
                "Use precise domain terminology without elementary scaffolding; emphasize algorithmic novelty, "
                "theoretical assumptions, asymptotic/compute trade-offs, ablation sensitivity, and subtle "
                "experimental limitations."
            )
        else:
            level_guidance = (
                "Connect concepts to standard literature baselines, pair formal technical descriptions with "
                "clear intuitive explanations, and highlight key experimental design choices and trade-offs."
            )

        math_key = self.math_comfort_level.strip().lower()
        if any(k in math_key for k in ("concept", "low", "beginner", "basic")):
            math_guidance = (
                "Translate every mathematical symbol into plain language first, explain what increases or "
                "decreases when each parameter changes, and keep derivations intuitive."
            )
        elif any(k in math_key for k in ("advanced", "expert", "high", "formal")):
            math_guidance = (
                "Preserve full mathematical rigor, highlight gradient/optimization behavior, matrix dimensions, "
                "and boundary/stability conditions alongside clear intuition."
            )
        else:
            math_guidance = (
                "Pair clean LaTeX equations with step-by-step intuition, explicit symbol roles, and concrete "
                "numerical or geometric examples."
            )

        field_clause = f"; Primary Field={self.primary_field}" if self.primary_field else ""
        return (
            f"Target Reader Profile: Academic Level={self.academic_level}; "
            f"Domain Familiarity={self.domain_familiarity}; "
            f"Math Comfort={self.math_comfort_level}; "
            f"Preferred Style={self.preferred_explanation_style}{field_clause}.\n"
            f"- Level Calibration: {level_guidance}\n"
            f"- Math Calibration: {math_guidance}\n"
            f"- Style Calibration: Match '{self.preferred_explanation_style}' phrasing consistently across all sections."
        )

    def to_snapshot(self) -> Dict[str, Any]:
        return {
            "academic_level": self.academic_level,
            "domain_familiarity": self.domain_familiarity,
            "math_comfort_level": self.math_comfort_level,
            "preferred_explanation_style": self.preferred_explanation_style,
            "primary_field": self.primary_field,
        }
