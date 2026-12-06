from __future__ import annotations

import argparse
import asyncio
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import psutil

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import SlaThresholds
from pdf_factory import SyntheticPdfGenerator
from stub_docling import DeterministicDoclingFactory


@dataclass(frozen=True)
class ResourceTelemetrySnapshot:
    """Immutable RAM and optional GPU VRAM sample."""

    rss_mb: float
    vram_used_mb: Optional[float]


@dataclass(frozen=True)
class IterationBenchmarkResult:
    """Immutable timing and validation metrics for a single pipeline execution."""

    iteration: int
    total_seconds: float
    stage_seconds: Dict[str, float]
    section_count: int
    peak_rss_mb: float
    peak_vram_mb: Optional[float]
    passed_section_invariant: bool


class TelemetrySampler:
    """Samples process RSS memory and optional NVIDIA GPU VRAM via nvidia-smi."""

    def __init__(self) -> None:
        self._process = psutil.Process(os.getpid())
        self._has_nvidia_smi = shutil.which("nvidia-smi") is not None

    def sample(self) -> ResourceTelemetrySnapshot:
        rss_mb = self._process.memory_info().rss / (1024 * 1024)
        vram_mb: Optional[float] = None
        if self._has_nvidia_smi:
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=2,
                ).strip()
                if out:
                    vram_mb = max(float(line.strip()) for line in out.splitlines() if line.strip())
            except Exception:
                vram_mb = None
        return ResourceTelemetrySnapshot(rss_mb=round(rss_mb, 2), vram_used_mb=vram_mb)


class PipelineBenchmarkRunner:
    """Benchmarks Prism 2.0's PaperAnalysisPipeline across stages and captures memory/VRAM."""

    def __init__(self, mode: str = "mock", thresholds: SlaThresholds | None = None) -> None:
        self._mode = mode
        self._thresholds = thresholds or SlaThresholds()
        self._sampler = TelemetrySampler()
        self._pdf_gen = SyntheticPdfGenerator(default_size_mb=0.05)

    async def run(self, iterations: int = 3) -> List[IterationBenchmarkResult]:
        if self._mode == "mock":
            os.environ["LLM_PROVIDER"] = "mock"
            os.environ["EMBEDDING_PROVIDER"] = "mock"

        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
        from sqlalchemy.future import select

        import app.database.models  # noqa: F401
        from app.core.cache import InMemoryCacheService
        from app.database.models.models import AnalysisJob, AnalysisResult, Paper, User
        from app.database.session import Base
        from app.services.document_parser.docling_parser import DoclingDocumentParser
        from app.workers.pipeline.pipeline_orchestrator import PaperAnalysisPipeline
        from app.workers.pipeline.pipeline_stage import (
            DoclingParsingStage,
            FigureFilterStage,
            IPipelineStage,
            MultiAgentAnalysisStage,
            PersistenceStage,
        )

        class TimedStageProxy(IPipelineStage):
            def __init__(self, inner: IPipelineStage, timings: Dict[str, float], sampler: TelemetrySampler, rss_samples: List[float], vram_samples: List[float]) -> None:
                self._inner = inner
                self._timings = timings
                self._sampler = sampler
                self._rss_samples = rss_samples
                self._vram_samples = vram_samples

            async def process(self, context) -> None:
                t0 = time.perf_counter()
                await self._inner.process(context)
                elapsed = time.perf_counter() - t0
                self._timings[self._inner.__class__.__name__] = round(elapsed, 4)
                snap = self._sampler.sample()
                self._rss_samples.append(snap.rss_mb)
                if snap.vram_used_mb is not None:
                    self._vram_samples.append(snap.vram_used_mb)

        engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

        results: List[IterationBenchmarkResult] = []
        tmp_dir = Path(tempfile.mkdtemp(prefix="prism_pipe_bench_"))
        try:
            for idx in range(1, iterations + 1):
                pdf = self._pdf_gen.build_unique_pdf(target_bytes=8192)
                pdf_path = tmp_dir / pdf.filename
                pdf_path.write_bytes(pdf.content)

                stage_timings: Dict[str, float] = {}
                rss_samples: List[float] = [self._sampler.sample().rss_mb]
                vram_samples: List[float] = []

                parsing_stage = (
                    DoclingParsingStage(
                        parser=DoclingDocumentParser(converter_factory=DeterministicDoclingFactory.create)
                    )
                    if self._mode == "mock"
                    else DoclingParsingStage()
                )
                stages: List[IPipelineStage] = [
                    TimedStageProxy(parsing_stage, stage_timings, self._sampler, rss_samples, vram_samples),
                    TimedStageProxy(FigureFilterStage(), stage_timings, self._sampler, rss_samples, vram_samples),
                    TimedStageProxy(MultiAgentAnalysisStage(), stage_timings, self._sampler, rss_samples, vram_samples),
                    TimedStageProxy(PersistenceStage(), stage_timings, self._sampler, rss_samples, vram_samples),
                ]
                pipeline = PaperAnalysisPipeline(
                    stages=stages,
                    cache=InMemoryCacheService(),
                    enable_phase2_enrichment=False,
                )

                async with session_maker() as db:
                    uid = f"bench-u-{uuid.uuid4().hex[:8]}"
                    pid = f"bench-p-{uuid.uuid4().hex[:8]}"
                    jid = f"bench-j-{uuid.uuid4().hex[:8]}"
                    db.add(User(id=uid, email=f"{uid}@prism-test.local", name="Bench User", hashed_password="x"))
                    db.add(
                        Paper(
                            id=pid,
                            user_id=uid,
                            title=f"Benchmark Paper {idx}",
                            file_path=str(pdf_path),
                            file_size_bytes=pdf.size_bytes,
                            content_sha256=uuid.uuid4().hex * 2,
                        )
                    )
                    db.add(AnalysisJob(id=jid, paper_id=pid, status="QUEUED", current_step="Queued", progress_percentage=0.0))
                    await db.commit()

                    t_start = time.perf_counter()
                    await pipeline.execute(jid, db)
                    await pipeline.wait_for_background_tasks()
                    total_s = round(time.perf_counter() - t_start, 4)

                    res_row = (
                        await db.execute(select(AnalysisResult).where(AnalysisResult.paper_id == pid))
                    ).scalar_one_or_none()
                    sec_count = int(res_row.section_count or 0) if res_row else 0

                results.append(
                    IterationBenchmarkResult(
                        iteration=idx,
                        total_seconds=total_s,
                        stage_seconds=stage_timings,
                        section_count=sec_count,
                        peak_rss_mb=max(rss_samples),
                        peak_vram_mb=max(vram_samples) if vram_samples else None,
                        passed_section_invariant=(4 <= sec_count <= 5),
                    )
                )
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            await engine.dispose()

        return results


def main() -> int:
    parser = argparse.ArgumentParser(description="Prism 2.0 AI Pipeline Benchmark Runner")
    parser.add_argument("--mode", choices=["mock", "live-llm"], default="mock")
    parser.add_argument("--live-llm", action="store_true", help="Alias for --mode live-llm")
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument(
        "--output",
        type=str,
        default=str(Path(__file__).resolve().parent / "reports" / "pipeline_benchmark.json"),
    )
    args = parser.parse_args()
    mode = "live-llm" if args.live_llm else args.mode

    runner = PipelineBenchmarkRunner(mode=mode)
    runs = asyncio.run(runner.run(iterations=args.iterations))

    durations = [r.total_seconds for r in runs]
    summary = {
        "mode": mode,
        "iterations": args.iterations,
        "mean_seconds": round(statistics.mean(durations), 4),
        "max_seconds": round(max(durations), 4),
        "all_sections_valid_4_to_5": all(r.passed_section_invariant for r in runs),
        "runs": [asdict(r) for r in runs],
    }

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"\n=== PRISM 2.0 PIPELINE BENCHMARK ({mode}) ===")
    print(f"Iterations: {args.iterations} | Mean: {summary['mean_seconds']}s | Max: {summary['max_seconds']}s")
    print(f"4-5 Section Invariant: {summary['all_sections_valid_4_to_5']}")
    print(f"Report written to: {out_path}")

    return 0 if summary["all_sections_valid_4_to_5"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
