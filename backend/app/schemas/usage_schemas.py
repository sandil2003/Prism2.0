from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel


class RpmBucketResponse(BaseModel):
    """Single 1-minute UTC bucket in the rolling RPM timeline."""

    minute_utc: str
    requests: int
    tokens: int


class AgentUsageBreakdownResponse(BaseModel):
    """Aggregated token consumption and latency per agent and model."""

    agent_name: str
    model_name: str
    request_count: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    avg_latency_seconds: float


class RecentAgentRunResponse(BaseModel):
    """Individual AgentRun entry surfaced in the recent activity log."""

    id: str
    paper_id: Optional[str] = None
    paper_title: Optional[str] = None
    agent_name: str
    model_name: str
    thinking_mode: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    latency_seconds: float
    status: str
    retry_count: int
    created_at: datetime


class UsageSummaryResponse(BaseModel):
    """Aggregated user-scoped token usage, rolling RPM, and daily quota summary."""

    window: str
    paper_id: Optional[str] = None
    current_rpm: int
    peak_rpm: int
    average_rpm: float
    total_requests: int
    failed_requests: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    avg_latency_seconds: float
    daily_analyses_used: int
    daily_analyses_limit: int
    rpm_timeline: List[RpmBucketResponse]
    breakdown_by_agent: List[AgentUsageBreakdownResponse]
    recent_runs: List[RecentAgentRunResponse]
    generated_at: datetime
