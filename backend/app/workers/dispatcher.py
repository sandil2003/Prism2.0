"""Split-plane durable job dispatching abstraction (in-process dev vs. Upstash QStash HTTP callbacks)."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Optional

import httpx
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.cache import ICacheService
from app.core.config import settings
from app.core.logging import logger
from app.database.session import AsyncSessionLocal
from app.domain.value_objects import BackgroundProfileVO
from app.services.results_service import AnalysisResultsService
from app.services.storage.file_storage_service import IFileStorageService
from app.workers.pipeline_worker import PipelineWorker


class IJobDispatcher(ABC):
    """Decouples the synchronous API serving plane from the offline AI ingestion plane."""

    @abstractmethod
    async def dispatch_analysis(self, job_id: str) -> None:
        """Dispatch a new paper analysis job for asynchronous execution."""
        pass

    @abstractmethod
    async def dispatch_regeneration(
        self,
        job_id: str,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
        session_maker: async_sessionmaker[AsyncSession],
        cache: ICacheService,
        storage_service: IFileStorageService,
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> None:
        """Dispatch a profile-calibrated comprehension regeneration job."""
        pass


class InProcessJobDispatcher(IJobDispatcher):
    """Local development & test dispatcher executing jobs in-process."""

    async def dispatch_analysis(self, job_id: str) -> None:
        logger.info(f"InProcessJobDispatcher: scheduling analysis job {job_id}")

        async def _run_job(jid: str) -> None:
            async with AsyncSessionLocal() as session:
                await PipelineWorker.process_analysis_job(jid, session)

        asyncio.create_task(_run_job(job_id))

    async def dispatch_regeneration(
        self,
        job_id: str,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
        session_maker: async_sessionmaker[AsyncSession],
        cache: ICacheService,
        storage_service: IFileStorageService,
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> None:
        if background_tasks is not None:
            background_tasks.add_task(
                AnalysisResultsService.execute_regeneration_job,
                job_id=job_id,
                paper_id=paper_id,
                profile=profile,
                session_maker=session_maker,
                cache=cache,
                storage_service=storage_service,
            )
            return

        asyncio.create_task(
            AnalysisResultsService.execute_regeneration_job(
                job_id=job_id,
                paper_id=paper_id,
                profile=profile,
                session_maker=session_maker,
                cache=cache,
                storage_service=storage_service,
            )
        )


class QStashJobDispatcher(IJobDispatcher):
    """
    Production durable dispatcher publishing jobs to Upstash QStash so long-running
    AI pipelines execute inside an active HTTP worker request with automatic retries.
    """

    def __init__(
        self,
        qstash_url: str = settings.QSTASH_URL,
        qstash_token: str = settings.QSTASH_TOKEN or "",
        public_backend_url: str = settings.PUBLIC_BACKEND_URL or "",
        worker_secret: str = settings.INTERNAL_WORKER_SECRET or "",
    ) -> None:
        self._qstash_url = qstash_url.rstrip("/")
        self._qstash_token = qstash_token
        self._public_backend_url = public_backend_url.rstrip("/")
        self._worker_secret = worker_secret

    async def _publish(self, payload: dict) -> None:
        if not self._qstash_token or not self._public_backend_url or not self._worker_secret:
            raise RuntimeError("QStashJobDispatcher requires QSTASH_TOKEN, PUBLIC_BACKEND_URL, and INTERNAL_WORKER_SECRET.")

        target_url = f"{self._public_backend_url}{settings.API_V1_STR}/internal/jobs/execute"
        publish_url = f"{self._qstash_url}/v2/publish/{target_url}"
        headers = {
            "Authorization": f"Bearer {self._qstash_token}",
            "Content-Type": "application/json",
            "Upstash-Retries": "3",
            "Upstash-Forward-X-Worker-Secret": self._worker_secret,
        }
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(publish_url, json=payload, headers=headers)
            resp.raise_for_status()
        logger.info(f"QStashJobDispatcher: queued {payload.get('type')} job {payload.get('job_id')}")

    async def dispatch_analysis(self, job_id: str) -> None:
        await self._publish({"type": "analysis", "job_id": job_id})

    async def dispatch_regeneration(
        self,
        job_id: str,
        paper_id: str,
        user_id: str,
        profile: BackgroundProfileVO,
        session_maker: async_sessionmaker[AsyncSession],
        cache: ICacheService,
        storage_service: IFileStorageService,
        background_tasks: Optional[BackgroundTasks] = None,
    ) -> None:
        await self._publish(
            {
                "type": "regeneration",
                "job_id": job_id,
                "paper_id": paper_id,
                "user_id": user_id,
            }
        )


def build_job_dispatcher() -> IJobDispatcher:
    """Factory selecting durable QStash dispatch in production or in-process for local/tests."""
    if (
        settings.JOB_DISPATCHER.strip().lower() == "qstash"
        and settings.QSTASH_TOKEN
        and settings.PUBLIC_BACKEND_URL
        and settings.INTERNAL_WORKER_SECRET
    ):
        return QStashJobDispatcher()
    return InProcessJobDispatcher()
