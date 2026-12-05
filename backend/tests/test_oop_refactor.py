import pytest
from unittest.mock import AsyncMock, MagicMock
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

from app.domain.value_objects import Chunk, ParsedSection, ParsedDocument
from app.services.chunking.smart_chunker import SectionAwareSmartChunker
from app.services.visualization.renderers import (
    IVisualizationRenderer,
    VisualizationRendererFactory,
    FunctionPlotRenderer,
    ConceptualDiagramRenderer,
)
from app.schemas.schemas import VisualizationSpec
from app.database.models.models import Paper, AnalysisJob, AnalysisResult, Visualization
from app.repositories.paper_repository import IPaperRepository
from app.repositories.job_repository import IJobRepository
from app.repositories.citation_repository import ICitationRepository
from app.repositories.analysis_result_repository import IAnalysisResultRepository
from app.services.storage.file_storage_service import IFileStorageService
from app.services.paper_service import PaperService
from app.services.results_service import AnalysisResultsService
from app.workers.pipeline.pipeline_context import PipelineContext
from app.workers.pipeline.pipeline_stage import IPipelineStage
from app.workers.pipeline.pipeline_orchestrator import PaperAnalysisPipeline


def test_value_object_immutability():
    """Verify that domain value objects are strictly immutable."""
    chunk = Chunk(chunk_index=0, section_title="Intro", content="Hello world")
    assert chunk.chunk_index == 0
    assert chunk.token_count == 2

    with pytest.raises(FrozenInstanceError):
        chunk.chunk_index = 5  # Cannot mutate frozen dataclass

    sec = ParsedSection(section_number="1", title="Abstract", start_page=1, end_page=1, content="Text")
    with pytest.raises(FrozenInstanceError):
        sec.title = "New Title"


def test_chunker_strategy():
    """Verify that SectionAwareSmartChunker chunks documents properly."""
    doc = ParsedDocument(
        title="Attention Mechanism",
        authors=["Vaswani"],
        abstract="Deep learning",
        page_count=1,
        sections=[
            ParsedSection("1", "Section 1", 1, 1, "Para A\n\nPara B"),
            ParsedSection("2", "Section 2", 1, 1, "Para C\n\nPara D")
        ],
        raw_text="Attention mechanism raw text",
        equations=[],
        citations=[]
    )
    chunker = SectionAwareSmartChunker(default_target_words=10)
    chunks = chunker.chunk_document(doc)
    assert len(chunks) >= 2
    assert all(isinstance(c, Chunk) for c in chunks)


def test_visualization_strategy_and_factory():
    """Verify polymorphic rendering dispatch via VisualizationRendererFactory."""
    func_renderer = VisualizationRendererFactory.get_renderer("function")
    assert isinstance(func_renderer, FunctionPlotRenderer)

    concept_renderer = VisualizationRendererFactory.get_renderer("conceptual")
    assert isinstance(concept_renderer, ConceptualDiagramRenderer)

    # Test custom strategy registration (Open-Closed Principle)
    class CustomRenderer(IVisualizationRenderer):
        def render(self, spec: VisualizationSpec, file_path: str):
            return file_path, "<svg>custom</svg>"

    VisualizationRendererFactory.register_renderer("custom_chart", CustomRenderer())
    resolved = VisualizationRendererFactory.get_renderer("custom_chart")
    assert isinstance(resolved, CustomRenderer)
    _, svg = resolved.render(
        VisualizationSpec(id="c1", type="custom_chart", title="Custom", description="Custom vis"),
        "dummy.png"
    )
    assert svg == "<svg>custom</svg>"


@pytest.mark.asyncio
async def test_paper_service_business_logic():
    """Verify PaperService coordinates repositories and storage cleanly without direct ORM coupling."""
    mock_paper_repo = AsyncMock(spec=IPaperRepository)
    mock_job_repo = AsyncMock(spec=IJobRepository)
    mock_citation_repo = AsyncMock(spec=ICitationRepository)
    mock_storage = AsyncMock(spec=IFileStorageService)

    mock_storage.save_file.return_value = ("file-123", "/path/to/file.pdf")

    service = PaperService(
        paper_repo=mock_paper_repo,
        job_repo=mock_job_repo,
        citation_repo=mock_citation_repo,
        storage_service=mock_storage,
    )

    # Valid PDF upload (starts with %PDF)
    pdf_bytes = b"%PDF-1.4 test content here"
    job = await service.upload_paper(
        filename="test_paper.pdf",
        content_type="application/pdf",
        file_bytes=pdf_bytes,
    )

    assert mock_storage.save_file.called
    assert mock_paper_repo.add.called
    assert mock_job_repo.add.called
    assert job.status == "UPLOADING"

    # Invalid PDF upload rejection
    with pytest.raises(ValueError):
        await service.upload_paper(
            filename="bad.txt",
            content_type="text/plain",
            file_bytes=b"not a pdf",
        )


@pytest.mark.asyncio
async def test_analysis_results_service():
    """Verify AnalysisResultsService aggregates results and attaches SVG visualizations."""
    mock_results_repo = AsyncMock(spec=IAnalysisResultRepository)
    mock_paper_repo = AsyncMock(spec=IPaperRepository)

    paper = Paper(
        id="paper-1",
        title="Self-Attention",
        authors=["Vaswani"],
        abstract="Summary",
        file_path="/file.pdf",
        file_size_bytes=100
    )
    result = AnalysisResult(
        id="res-1",
        paper_id="paper-1",
        section_overview={
            "paper_title": "Self-Attention",
            "high_level_summary": "Paper overview",
            "sections": []
        },
        math_visuals={
            "core_equations": [],
            "visualizations": [
                {"id": "v1", "type": "function", "title": "Sigmoid", "description": "Sigmoid Curve"}
            ]
        },
        related_research={"prior_work": [], "future_directions": []},
        validation_status={"passed": True, "confidence": 0.98, "issues": []},
        created_at=datetime.now(timezone.utc)
    )
    vis = Visualization(
        id="v-1",
        paper_id="paper-1",
        title="Sigmoid",
        vis_type="function",
        svg_content="<svg>rendered sigmoid</svg>"
    )

    mock_results_repo.get_by_paper_id.return_value = result
    mock_paper_repo.get_by_id.return_value = paper
    mock_results_repo.get_visualizations_by_paper_id.return_value = [vis]

    service = AnalysisResultsService(
        results_repo=mock_results_repo,
        paper_repo=mock_paper_repo,
    )

    response = await service.get_analysis_result("paper-1")
    assert response is not None
    assert response.paper_id == "paper-1"
    assert response.title == "Self-Attention"
    # Verify SVG augmentation
    assert response.math_visuals.visualizations[0].svg_content == "<svg>rendered sigmoid</svg>"


@pytest.mark.asyncio
async def test_pipeline_stage_execution():
    """Verify pipeline stages can be executed sequentially in a modular Chain of Responsibility."""
    class DummyStage1(IPipelineStage):
        async def process(self, context: PipelineContext) -> None:
            await context.report_progress("STAGE_1", "Running Stage 1", 50.0)
            context.analysis_results["stage1"] = "done"

    class DummyStage2(IPipelineStage):
        async def process(self, context: PipelineContext) -> None:
            await context.report_progress("STAGE_2", "Running Stage 2", 100.0)
            context.analysis_results["stage2"] = "done"

    pipeline = PaperAnalysisPipeline(stages=[DummyStage1(), DummyStage2()])

    mock_session = AsyncMock()
    mock_job = AnalysisJob(id="job-1", paper_id="paper-1")
    mock_paper = Paper(id="paper-1", title="Test Paper", file_path="/file.pdf", file_size_bytes=10)

    # Mock execute queries
    mock_result_job = MagicMock()
    mock_result_job.scalar_one_or_none.return_value = mock_job
    mock_result_paper = MagicMock()
    mock_result_paper.scalar_one_or_none.return_value = mock_paper
    mock_session.execute.side_effect = [mock_result_job, mock_result_paper]

    await pipeline.execute("job-1", mock_session)
    assert mock_session.commit.called
    assert mock_job.status == "STAGE_2"
    assert mock_job.progress_percentage == 100.0
