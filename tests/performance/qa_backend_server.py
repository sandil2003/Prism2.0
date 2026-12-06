from __future__ import annotations

import os
import sys
from pathlib import Path

# Set deterministic mock providers BEFORE importing app.core.config.settings
os.environ.setdefault("LLM_PROVIDER", "mock")
os.environ.setdefault("EMBEDDING_PROVIDER", "mock")

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
PERF_DIR = Path(__file__).resolve().parent

for p in (str(BACKEND_DIR), str(PERF_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

import uvicorn
from app.main import app
from app.services.document_parser.docling_parser import DoclingDocumentParser
from app.workers.pipeline.pipeline_orchestrator import PaperAnalysisPipeline
from app.workers.pipeline.pipeline_stage import (
    DoclingParsingStage,
    FigureFilterStage,
    MultiAgentAnalysisStage,
    PersistenceStage,
)
from app.workers.pipeline_worker import PipelineWorker
from stub_docling import DeterministicDoclingFactory


class QaBackendServerLauncher:
    """Launches FastAPI with mock LLM/Embeddings and deterministic Docling stub for E2E & load tests."""

    def __init__(self, host: str = "127.0.0.1", port: int = 8000) -> None:
        self._host = host
        self._port = port

    def configure_test_pipeline(self) -> None:
        stub_parser = DoclingDocumentParser(converter_factory=DeterministicDoclingFactory.create)
        PipelineWorker._pipeline = PaperAnalysisPipeline(
            stages=[
                DoclingParsingStage(parser=stub_parser),
                FigureFilterStage(),
                MultiAgentAnalysisStage(),
                PersistenceStage(),
            ]
        )

    def run(self) -> None:
        self.configure_test_pipeline()
        uvicorn.run(app, host=self._host, port=self._port, log_level="warning")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Prism 2.0 QA Backend Server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=int(os.getenv("QA_BACKEND_PORT", "8010")))
    args = parser.parse_args()
    QaBackendServerLauncher(host=args.host, port=args.port).run()
