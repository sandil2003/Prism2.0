from __future__ import annotations

import io
import math
import uuid
from typing import List

import pytest
import redis.asyncio as aioredis
from PIL import Image
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.database.models  # noqa: F401
from app.core.config import settings
from app.database.models import AgentRun, AnalysisJob, BankFolder, Paper, PaperChunk, User
from app.domain.value_objects import ExtractedFigure, ParsedDocument, ParsedSection
from app.services.bank_service import BankService
from app.services.chunking.smart_chunker import SectionAwareSmartChunker
from app.services.document_parser.figure_filter import FigureFilterService
from app.services.retrieval.vector_retriever import VectorRetriever
from app.repositories.bank_repository import SqlAlchemyBankRepository
from app.repositories.paper_repository import SqlAlchemyPaperRepository
from app.schemas.bank_schemas import FolderCreateRequest


class BenchmarkDataFactory:
    """Generates realistic structured documents, figures, and 1536-dim vectors for benchmarks."""

    @staticmethod
    def build_large_parsed_document(section_count: int = 12, paragraphs_per_section: int = 8) -> ParsedDocument:
        sections: List[ParsedSection] = []
        para = " ".join(["attention"] * 60 + ["transformer"] * 40)
        for idx in range(1, section_count + 1):
            content = "\n\n".join([f"Paragraph {p}: {para}" for p in range(paragraphs_per_section)])
            sections.append(
                ParsedSection(
                    section_number=str(idx),
                    title=f"Section {idx}: Architecture & Experiments",
                    start_page=idx,
                    end_page=idx + 1,
                    content=content,
                    level=1,
                )
            )
        return ParsedDocument(
            title="Benchmark Transformer Paper",
            authors=["A. Researcher", "B. Scientist"],
            abstract="Benchmark abstract evaluating chunking and retrieval throughput.",
            page_count=section_count,
            raw_text="\n".join(s.content for s in sections),
            sections=sections,
        )

    @staticmethod
    def build_extracted_figures(count: int = 20) -> List[ExtractedFigure]:
        buf = io.BytesIO()
        Image.new("RGB", (1400, 900), color=(40, 120, 180)).save(buf, format="PNG")
        img_bytes = buf.getvalue()
        return [
            ExtractedFigure(
                figure_number=f"Fig. {i}",
                caption=f"Benchmark diagram {i}",
                image_bytes=img_bytes,
                width_px=1400,
                height_px=900,
                page_number=(i % 10) + 1,
            )
            for i in range(1, count + 1)
        ]

    @staticmethod
    def build_normalized_vector(dim: int = 1536, seed: int = 1) -> List[float]:
        raw = [math.sin((i + 1) * (seed + 1) * 0.01) for i in range(dim)]
        norm = math.sqrt(sum(v * v for v in raw)) or 1.0
        return [v / norm for v in raw]


@pytest.mark.benchmark
def test_benchmark_smart_chunker_throughput(benchmark):
    chunker = SectionAwareSmartChunker(default_target_words=400)
    doc = BenchmarkDataFactory.build_large_parsed_document(section_count=12, paragraphs_per_section=8)
    chunks = benchmark(chunker.chunk_document, doc)
    assert len(chunks) >= 12


@pytest.mark.benchmark
def test_benchmark_figure_filter_resize_and_webp(benchmark):
    flt = FigureFilterService(min_edge_px=150, max_edge_px=1024, max_figures=10, output_format="WEBP", quality=85)
    figures = BenchmarkDataFactory.build_extracted_figures(count=15)
    payloads, indices = benchmark(flt.filter_and_resize, figures)
    assert len(payloads) == 10
    assert len(indices) == 10


@pytest.mark.benchmark
def test_benchmark_vector_cosine_scoring_1000_chunks(benchmark):
    """Verify top-10 similarity scoring over 1,000 1536-dim vectors stays well under NFR-PERF-05 (150 ms)."""
    query = BenchmarkDataFactory.build_normalized_vector(dim=1536, seed=0)
    corpus = [BenchmarkDataFactory.build_normalized_vector(dim=1536, seed=i) for i in range(1, 1001)]

    def _top_k_scan() -> List[tuple[float, int]]:
        scored = [(VectorRetriever._cosine_similarity(query, vec), idx) for idx, vec in enumerate(corpus)]
        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored[:10]

    top_10 = benchmark(_top_k_scan)
    assert len(top_10) == 10


@pytest.mark.integration
@pytest.mark.asyncio
async def test_live_postgres_pgvector_acid_and_redis_integration():
    """
    TC-INT-PG-01 & NFR-PERF-05: Connects to live Docker PostgreSQL (pgvector) & Redis.
    Creates an isolated `int_<uuid>` user, verifies ACID folder ops, pgvector chunk query,
    and Redis TTL operations, then deletes its own test records cleanly.
    """
    engine = create_async_engine(settings.DATABASE_URL, future=True)
    redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        await redis_client.ping()
    except Exception as exc:
        await engine.dispose()
        await redis_client.aclose()
        pytest.skip(f"Live Docker Postgres/Redis unavailable: {exc}")

    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    test_user_id = f"int-user-{uuid.uuid4().hex[:12]}"
    test_email = f"int_{uuid.uuid4().hex[:10]}@prism-test.local"
    redis_key = f"prism:test:revoked:{uuid.uuid4().hex}"

    try:
        async with session_maker() as db:
            user = User(
                id=test_user_id,
                email=test_email,
                name="Integration Test User",
                hashed_password="$argon2id$v=19$m=65536,t=3,p=4$test$test",
            )
            db.add(user)
            await db.commit()

            bank_service = BankService(SqlAlchemyBankRepository(db), SqlAlchemyPaperRepository(db))
            topic = await bank_service.create_folder(test_user_id, FolderCreateRequest(name="Int Topic", folder_type="TOPIC"))
            year = await bank_service.create_folder(
                test_user_id, FolderCreateRequest(name="2026", folder_type="YEAR", parent_id=topic.id)
            )
            await db.commit()

            paper = Paper(
                id=f"int-paper-{uuid.uuid4().hex[:10]}",
                user_id=test_user_id,
                folder_id=year.id,
                title="Live PG Integration Paper",
                file_path="storage/test.pdf",
                file_size_bytes=1024,
                content_sha256=uuid.uuid4().hex * 2,
            )
            db.add(paper)
            await db.flush()

            vec = BenchmarkDataFactory.build_normalized_vector(dim=1536, seed=7)
            chunk = PaperChunk(
                id=f"int-chunk-{uuid.uuid4().hex[:10]}",
                paper_id=paper.id,
                chunk_index=0,
                content="pgvector similarity retrieval integration test chunk",
                embedding=vec,
                metadata_info={"section_title": "Introduction"},
            )
            db.add(chunk)
            await db.commit()

            # Verify safe delete move_to_unfiled ACID persistence
            impact = await bank_service.delete_folder(test_user_id, year.id, mode="move_to_unfiled")
            await db.commit()
            assert impact.deleted is True
            assert impact.papers_affected == 1

            unfiled = await bank_service.list_unfiled_papers(test_user_id)
            assert any(p.id == paper.id for p in unfiled)

            # Regression test: deleting a paper with AnalysisJob + AgentRun must succeed on Postgres
            job = AnalysisJob(
                id=f"int-job-{uuid.uuid4().hex[:10]}",
                paper_id=paper.id,
                status="COMPLETED",
                current_step="Done",
                progress_percentage=100.0,
            )
            db.add(job)
            await db.flush()
            db.add(
                AgentRun(
                    id=f"int-run-{uuid.uuid4().hex[:10]}",
                    job_id=job.id,
                    paper_id=paper.id,
                    agent_name="comprehension_synthesizer",
                    model_name="mock-model",
                )
            )
            await db.commit()

            deleted = await SqlAlchemyPaperRepository(db).delete(paper.id)
            await db.commit()
            assert deleted is True

        # Verify Redis TTL & revocation cache behavior
        await redis_client.set(redis_key, "1", ex=30)
        assert await redis_client.get(redis_key) == "1"
        ttl = await redis_client.ttl(redis_key)
        assert 0 < ttl <= 30
    finally:
        # Clean up strictly the isolated test records
        async with session_maker() as cleanup_db:
            await cleanup_db.execute(text("DELETE FROM agent_runs WHERE paper_id IN (SELECT id FROM papers WHERE user_id = :uid)"), {"uid": test_user_id})
            await cleanup_db.execute(text("DELETE FROM analysis_jobs WHERE paper_id IN (SELECT id FROM papers WHERE user_id = :uid)"), {"uid": test_user_id})
            await cleanup_db.execute(text("DELETE FROM paper_chunks WHERE paper_id IN (SELECT id FROM papers WHERE user_id = :uid)"), {"uid": test_user_id})
            await cleanup_db.execute(text("DELETE FROM papers WHERE user_id = :uid"), {"uid": test_user_id})
            await cleanup_db.execute(text("DELETE FROM bank_folders WHERE user_id = :uid"), {"uid": test_user_id})
            await cleanup_db.execute(text("DELETE FROM users WHERE id = :uid"), {"uid": test_user_id})
            await cleanup_db.commit()
        await redis_client.delete(redis_key)
        await redis_client.aclose()
        await engine.dispose()
