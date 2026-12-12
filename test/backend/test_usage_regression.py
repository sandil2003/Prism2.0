"""Regression tests for user-scoped Token Usage, rolling RPM telemetry, and paper-deletion persistence."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import pytest

from app.core.config import settings
from app.database.models.models import AgentRun, AnalysisJob, Paper

pytestmark = pytest.mark.regression


def test_usage_requires_authentication_regression(api_ctx):
    client, _, _, _ = api_ctx
    resp = client.get("/api/v1/usage/summary")
    assert resp.status_code == 401


def test_usage_empty_state_and_quota_regression(api_ctx, register_user):
    client, _, cache, _ = api_ctx
    signup, headers = register_user(email="usage_empty@prism.test")
    user_id = signup["user"]["id"]

    utc_day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    asyncio.run(cache.set(f"quota:analysis:{user_id}:{utc_day}", "3", ttl_seconds=3600))

    resp = client.get("/api/v1/usage/summary", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["window"] == "24h"
    assert data["current_rpm"] == 0
    assert data["peak_rpm"] == 0
    assert data["average_rpm"] == 0.0
    assert data["total_requests"] == 0
    assert data["failed_requests"] == 0
    assert data["input_tokens"] == 0
    assert data["output_tokens"] == 0
    assert data["total_tokens"] == 0
    assert data["daily_analyses_used"] == 3
    assert data["daily_analyses_limit"] == settings.DAILY_ANALYSIS_LIMIT_PER_USER
    assert len(data["rpm_timeline"]) == 15
    assert all(bucket["requests"] == 0 and bucket["tokens"] == 0 for bucket in data["rpm_timeline"])
    assert data["breakdown_by_agent"] == []
    assert data["recent_runs"] == []


@pytest.mark.security
def test_usage_tokens_rpm_windows_and_tenant_isolation_regression(api_ctx, register_user):
    client, session_maker, _, _ = api_ctx
    signup_a, headers_a = register_user(email="usage_a@prism.test")
    signup_b, headers_b = register_user(email="usage_b@prism.test")
    user_a = signup_a["user"]["id"]
    user_b = signup_b["user"]["id"]

    now = datetime.utcnow()

    async def _seed():
        async with session_maker() as session:
            paper_a1 = Paper(
                id="paper-a1",
                user_id=user_a,
                title="Attention Is All You Need",
                file_path="/tmp/a1.pdf",
                file_size_bytes=1024,
            )
            paper_a2 = Paper(
                id="paper-a2",
                user_id=user_a,
                title="Deep Residual Learning",
                file_path="/tmp/a2.pdf",
                file_size_bytes=2048,
            )
            paper_b1 = Paper(
                id="paper-b1",
                user_id=user_b,
                title="Private Tenant Paper",
                file_path="/tmp/b1.pdf",
                file_size_bytes=512,
            )
            session.add_all([paper_a1, paper_a2, paper_b1])
            await session.flush()

            runs = [
                # Two runs in last 60s for User A -> current_rpm == 2
                AgentRun(
                    user_id=user_a,
                    paper_id=paper_a1.id,
                    agent_name="ComprehensionAgent",
                    model_name="gemini-2.5-pro",
                    thinking_mode="medium",
                    input_tokens=1000,
                    output_tokens=500,
                    latency_seconds=2.0,
                    status="COMPLETED",
                    created_at=now - timedelta(seconds=15),
                ),
                AgentRun(
                    user_id=user_a,
                    paper_id=paper_a1.id,
                    agent_name="MathVisualAgent",
                    model_name="gemini-2.5-flash",
                    thinking_mode="off",
                    input_tokens=400,
                    output_tokens=200,
                    latency_seconds=1.0,
                    status="COMPLETED",
                    created_at=now - timedelta(seconds=35),
                ),
                # One run 5 minutes ago on second paper (failed)
                AgentRun(
                    user_id=user_a,
                    paper_id=paper_a2.id,
                    agent_name="RelatedWorksGapsAgent",
                    model_name="gemini-2.5-flash",
                    thinking_mode="off",
                    input_tokens=300,
                    output_tokens=100,
                    latency_seconds=1.5,
                    status="FAILED",
                    created_at=now - timedelta(minutes=5),
                ),
                # Historical run 2 days ago (excluded from 24h, included in all)
                AgentRun(
                    user_id=user_a,
                    paper_id=paper_a2.id,
                    agent_name="ComprehensionAgent",
                    model_name="gemini-2.5-pro",
                    thinking_mode="high",
                    input_tokens=2000,
                    output_tokens=800,
                    latency_seconds=3.5,
                    status="COMPLETED",
                    created_at=now - timedelta(days=2),
                ),
                # Tenant B run
                AgentRun(
                    user_id=user_b,
                    paper_id=paper_b1.id,
                    agent_name="ComprehensionAgent",
                    model_name="mock-multimodal",
                    thinking_mode="off",
                    input_tokens=120,
                    output_tokens=80,
                    latency_seconds=0.4,
                    status="COMPLETED",
                    created_at=now - timedelta(seconds=10),
                ),
            ]
            session.add_all(runs)
            await session.commit()

    asyncio.run(_seed())

    # User A: 24h window excludes 2-day-old run
    resp_24h = client.get("/api/v1/usage/summary?window=24h", headers=headers_a)
    assert resp_24h.status_code == 200
    u24 = resp_24h.json()
    assert u24["current_rpm"] == 2
    assert u24["peak_rpm"] >= 2
    assert u24["total_requests"] == 3
    assert u24["failed_requests"] == 1
    assert u24["input_tokens"] == 1700
    assert u24["output_tokens"] == 800
    assert u24["total_tokens"] == 2500
    assert len(u24["rpm_timeline"]) == 15
    assert sum(b["requests"] for b in u24["rpm_timeline"]) == 3
    assert u24["breakdown_by_agent"][0]["agent_name"] == "ComprehensionAgent"
    assert len(u24["recent_runs"]) == 3

    # User A: all window includes 2-day-old run while keeping live current_rpm == 2
    resp_all = client.get("/api/v1/usage/summary?window=all", headers=headers_a)
    assert resp_all.status_code == 200
    u_all = resp_all.json()
    assert u_all["current_rpm"] == 2
    assert u_all["total_requests"] == 4
    assert u_all["input_tokens"] == 3700
    assert u_all["output_tokens"] == 1600
    assert u_all["total_tokens"] == 5300

    # Paper-scoped filter for paper-a1
    resp_p1 = client.get("/api/v1/usage/summary?window=all&paper_id=paper-a1", headers=headers_a)
    assert resp_p1.status_code == 200
    p1 = resp_p1.json()
    assert p1["paper_id"] == "paper-a1"
    assert p1["total_requests"] == 2
    assert p1["total_tokens"] == 2100

    # Strict tenant isolation: User B only sees own data, 404 on User A's paper_id
    resp_b = client.get("/api/v1/usage/summary?window=all", headers=headers_b)
    assert resp_b.status_code == 200
    ub = resp_b.json()
    assert ub["current_rpm"] == 1
    assert ub["total_requests"] == 1
    assert ub["total_tokens"] == 200

    cross_tenant = client.get("/api/v1/usage/summary?paper_id=paper-a1", headers=headers_b)
    assert cross_tenant.status_code == 404


def test_usage_persists_after_paper_deletion_regression(api_ctx, register_user):
    client, session_maker, _, _ = api_ctx
    signup, headers = register_user(email="usage_delete_persist@prism.test")
    user_id = signup["user"]["id"]
    now = datetime.utcnow()

    async def _seed():
        async with session_maker() as session:
            paper = Paper(
                id="paper-del-1",
                user_id=user_id,
                title="Ephemeral Paper",
                file_path="/tmp/ephemeral.pdf",
                file_size_bytes=512,
            )
            session.add(paper)
            await session.flush()

            job = AnalysisJob(id="job-del-1", paper_id=paper.id, status="COMPLETED")
            session.add(job)
            await session.flush()

            # Include one run with user_id already set and one legacy run with user_id=None
            session.add_all(
                [
                    AgentRun(
                        user_id=user_id,
                        job_id=job.id,
                        paper_id=paper.id,
                        agent_name="ComprehensionAgent",
                        model_name="gemini-2.5-pro",
                        input_tokens=900,
                        output_tokens=300,
                        latency_seconds=1.2,
                        status="COMPLETED",
                        created_at=now - timedelta(seconds=12),
                    ),
                    AgentRun(
                        user_id=None,
                        job_id=job.id,
                        paper_id=paper.id,
                        agent_name="MathVisualAgent",
                        model_name="gemini-2.5-flash",
                        input_tokens=250,
                        output_tokens=150,
                        latency_seconds=0.8,
                        status="COMPLETED",
                        created_at=now - timedelta(seconds=24),
                    ),
                ]
            )
            await session.commit()

    asyncio.run(_seed())

    del_resp = client.delete("/api/v1/papers/paper-del-1", headers=headers)
    assert del_resp.status_code == 204

    usage_resp = client.get("/api/v1/usage/summary?window=all", headers=headers)
    assert usage_resp.status_code == 200
    summary = usage_resp.json()
    assert summary["total_requests"] == 2
    assert summary["current_rpm"] == 2
    assert summary["input_tokens"] == 1150
    assert summary["output_tokens"] == 450
    assert summary["total_tokens"] == 1600
    assert all(run["paper_id"] is None and run["paper_title"] is None for run in summary["recent_runs"])
