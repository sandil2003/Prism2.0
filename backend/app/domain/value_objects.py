import hashlib
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional


class ModelTier(str, Enum):
    """Logical model routing tiers separating reasoning synthesis from fast extraction."""

    PRIMARY = "primary"
    FAST = "fast"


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
        """Translate profile dimensions into concise instructions for the multimodal LLM."""
        return (
            f"Target Reader Profile: Academic Level={self.academic_level}; "
            f"Domain Familiarity={self.domain_familiarity}; "
            f"Math Comfort={self.math_comfort_level}; "
            f"Preferred Style={self.preferred_explanation_style}. "
            "Calibrate vocabulary, analogies, jargon definitions, and mathematical depth strictly to this reader."
        )

    def to_snapshot(self) -> Dict[str, Any]:
        return {
            "academic_level": self.academic_level,
            "domain_familiarity": self.domain_familiarity,
            "math_comfort_level": self.math_comfort_level,
            "preferred_explanation_style": self.preferred_explanation_style,
            "primary_field": self.primary_field,
        }
