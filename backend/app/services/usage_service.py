from abc import ABC, abstractmethod
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from app.core.cache import ICacheService
from app.core.config import settings
from app.database.models.models import AgentRun
from app.domain.value_objects import RpmBucketVO, UsageWindow
from app.repositories.usage_repository import IUsageRepository
from app.schemas.usage_schemas import (
    AgentUsageBreakdownResponse,
    RecentAgentRunResponse,
    RpmBucketResponse,
    UsageSummaryResponse,
)


class IUsageService(ABC):
    """Abstract service contract for computing user-scoped token usage and RPM telemetry."""

    @abstractmethod
    async def get_usage_summary(
        self,
        user_id: str,
        window: UsageWindow = UsageWindow.TWENTY_FOUR_HOURS,
        paper_id: Optional[str] = None,
        now_utc: Optional[datetime] = None,
    ) -> Optional[UsageSummaryResponse]:
        """Compute token consumption, rolling RPM metrics, breakdown, and recent runs."""
        pass


class UsageService(IUsageService):
    """Aggregates AgentRun telemetry and daily analysis quota for the authenticated user."""

    _TIMELINE_MINUTES = 15
    _RECENT_RUNS_LIMIT = 10

    def __init__(
        self,
        usage_repo: IUsageRepository,
        cache: ICacheService,
        daily_limit: int = settings.DAILY_ANALYSIS_LIMIT_PER_USER,
    ) -> None:
        self._usage_repo = usage_repo
        self._cache = cache
        self._daily_limit = daily_limit

    @staticmethod
    def _to_naive_utc(dt: Optional[datetime]) -> datetime:
        if dt is None:
            return datetime.utcnow()
        if dt.tzinfo is not None:
            return dt.astimezone(timezone.utc).replace(tzinfo=None)
        return dt

    @classmethod
    def _build_rpm_timeline(
        cls,
        recent_runs: List[AgentRun],
        now_utc: datetime,
    ) -> Tuple[int, List[RpmBucketVO]]:
        """Compute rolling 60-second current RPM and 15 chronological 1-minute UTC buckets."""
        cutoff_60s = now_utc - timedelta(seconds=60)
        current_rpm = sum(
            1 for run in recent_runs if run.created_at is not None and run.created_at >= cutoff_60s
        )

        current_minute_floor = now_utc.replace(second=0, microsecond=0)
        bucket_starts = [
            current_minute_floor - timedelta(minutes=(cls._TIMELINE_MINUTES - 1 - i))
            for i in range(cls._TIMELINE_MINUTES)
        ]
        counts: Dict[datetime, List[int]] = {dt: [0, 0] for dt in bucket_starts}

        for run in recent_runs:
            if run.created_at is None:
                continue
            minute_key = run.created_at.replace(second=0, microsecond=0)
            if minute_key in counts:
                counts[minute_key][0] += 1
                counts[minute_key][1] += int(run.input_tokens or 0) + int(run.output_tokens or 0)

        buckets = [
            RpmBucketVO(
                minute_utc=dt.strftime("%Y-%m-%dT%H:%M:00Z"),
                requests=counts[dt][0],
                tokens=counts[dt][1],
            )
            for dt in bucket_starts
        ]
        return current_rpm, buckets

    @staticmethod
    def _compute_peak_and_avg_rpm(
        window_rows: List[Tuple[AgentRun, Optional[str]]],
        timeline: List[RpmBucketVO],
        current_rpm: int,
    ) -> Tuple[int, float]:
        per_minute_counts: Dict[datetime, int] = defaultdict(int)
        for run, _ in window_rows:
            if run.created_at is not None:
                per_minute_counts[run.created_at.replace(second=0, microsecond=0)] += 1

        max_window_bucket = max(per_minute_counts.values(), default=0)
        max_timeline_bucket = max((b.requests for b in timeline), default=0)
        peak_rpm = max(current_rpm, max_window_bucket, max_timeline_bucket)

        total_recent = sum(b.requests for b in timeline)
        average_rpm = round(total_recent / float(len(timeline)), 2) if timeline else 0.0
        return peak_rpm, average_rpm

    @staticmethod
    def _build_agent_breakdown(
        window_rows: List[Tuple[AgentRun, Optional[str]]],
    ) -> List[AgentUsageBreakdownResponse]:
        grouped: Dict[Tuple[str, str], Dict[str, float]] = {}
        for run, _ in window_rows:
            key = (run.agent_name or "UnknownAgent", run.model_name or "unknown")
            entry = grouped.setdefault(
                key,
                {"count": 0, "input": 0, "output": 0, "latency": 0.0},
            )
            entry["count"] += 1
            entry["input"] += int(run.input_tokens or 0)
            entry["output"] += int(run.output_tokens or 0)
            entry["latency"] += float(run.latency_seconds or 0.0)

        items = [
            AgentUsageBreakdownResponse(
                agent_name=agent_name,
                model_name=model_name,
                request_count=int(stats["count"]),
                input_tokens=int(stats["input"]),
                output_tokens=int(stats["output"]),
                total_tokens=int(stats["input"]) + int(stats["output"]),
                avg_latency_seconds=round(stats["latency"] / stats["count"], 2) if stats["count"] else 0.0,
            )
            for (agent_name, model_name), stats in grouped.items()
        ]
        items.sort(key=lambda item: (item.total_tokens, item.request_count), reverse=True)
        return items

    async def _get_daily_analyses_used(self, user_id: str, now_utc: datetime) -> int:
        utc_day = now_utc.strftime("%Y-%m-%d")
        raw = await self._cache.get(f"quota:analysis:{user_id}:{utc_day}")
        if raw is None:
            return 0
        try:
            return max(0, int(raw))
        except (TypeError, ValueError):
            return 0

    async def get_usage_summary(
        self,
        user_id: str,
        window: UsageWindow = UsageWindow.TWENTY_FOUR_HOURS,
        paper_id: Optional[str] = None,
        now_utc: Optional[datetime] = None,
    ) -> Optional[UsageSummaryResponse]:
        if paper_id is not None:
            owns = await self._usage_repo.user_owns_paper(user_id=user_id, paper_id=paper_id)
            if not owns:
                return None

        now = self._to_naive_utc(now_utc)
        since_utc = window.cutoff_utc(now)
        window_rows = await self._usage_repo.list_user_runs(
            user_id=user_id,
            since_utc=since_utc,
            paper_id=paper_id,
        )

        rpm_since = now - timedelta(minutes=self._TIMELINE_MINUTES)
        recent_rpm_runs = await self._usage_repo.list_recent_runs_for_rpm(
            user_id=user_id,
            since_utc=rpm_since,
            paper_id=paper_id,
        )

        current_rpm, timeline_vos = self._build_rpm_timeline(recent_rpm_runs, now)
        peak_rpm, average_rpm = self._compute_peak_and_avg_rpm(window_rows, timeline_vos, current_rpm)

        total_requests = len(window_rows)
        failed_requests = sum(1 for run, _ in window_rows if (run.status or "COMPLETED") != "COMPLETED")
        input_tokens = sum(int(run.input_tokens or 0) for run, _ in window_rows)
        output_tokens = sum(int(run.output_tokens or 0) for run, _ in window_rows)
        total_tokens = input_tokens + output_tokens
        total_latency = sum(float(run.latency_seconds or 0.0) for run, _ in window_rows)
        avg_latency = round(total_latency / total_requests, 2) if total_requests else 0.0

        recent_runs = [
            RecentAgentRunResponse(
                id=run.id,
                paper_id=run.paper_id,
                paper_title=paper_title,
                agent_name=run.agent_name,
                model_name=run.model_name,
                thinking_mode=run.thinking_mode or "off",
                input_tokens=int(run.input_tokens or 0),
                output_tokens=int(run.output_tokens or 0),
                total_tokens=int(run.input_tokens or 0) + int(run.output_tokens or 0),
                latency_seconds=round(float(run.latency_seconds or 0.0), 2),
                status=run.status or "COMPLETED",
                retry_count=int(run.retry_count or 0),
                created_at=run.created_at or now,
            )
            for run, paper_title in window_rows[: self._RECENT_RUNS_LIMIT]
        ]

        daily_used = await self._get_daily_analyses_used(user_id=user_id, now_utc=now)

        return UsageSummaryResponse(
            window=window.value,
            paper_id=paper_id,
            current_rpm=current_rpm,
            peak_rpm=peak_rpm,
            average_rpm=average_rpm,
            total_requests=total_requests,
            failed_requests=failed_requests,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            avg_latency_seconds=avg_latency,
            daily_analyses_used=daily_used,
            daily_analyses_limit=self._daily_limit,
            rpm_timeline=[
                RpmBucketResponse(
                    minute_utc=bucket.minute_utc,
                    requests=bucket.requests,
                    tokens=bucket.tokens,
                )
                for bucket in timeline_vos
            ],
            breakdown_by_agent=self._build_agent_breakdown(window_rows),
            recent_runs=recent_runs,
            generated_at=now,
        )
