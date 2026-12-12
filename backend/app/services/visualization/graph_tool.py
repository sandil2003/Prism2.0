import asyncio
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from app.schemas.schemas import VisualizationSpec
from app.services.storage.file_storage_service import IFileStorageService, build_file_storage_service
from app.services.visualization.graph_generator import GraphGenerator


@dataclass(frozen=True)
class GraphToolResult:
    """Immutable result produced by executing the GraphGeneratorTool."""

    title: str
    vis_type: str
    image_path: str
    svg_content: str
    spec: VisualizationSpec


class IGraphGeneratorTool(ABC):
    """Tool contract exposing graph rendering capabilities to mathematical reasoning agents."""

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass

    @abstractmethod
    async def execute(self, spec: VisualizationSpec) -> GraphToolResult:
        """Render a VisualizationSpec into persisted PNG and SVG output."""
        pass


class GraphGeneratorTool(IGraphGeneratorTool):
    """Concrete tool wrapping GraphGenerator for agent-driven mathematical visualization."""

    def __init__(self, storage: Optional[IFileStorageService] = None) -> None:
        self._storage = storage

    @property
    def name(self) -> str:
        return "graph_generator"

    @property
    def description(self) -> str:
        return (
            "Renders mathematical functions, probability distributions, and conceptual diagrams "
            "into crisp SVG markup and PNG images."
        )

    async def execute(self, spec: VisualizationSpec) -> GraphToolResult:
        file_path, svg_str = await asyncio.to_thread(GraphGenerator.render_visualization, spec)
        stored_url = file_path
        if os.path.exists(file_path):
            storage = self._storage or build_file_storage_service()
            with open(file_path, "rb") as f:
                png_bytes = f.read()
            stored_url = await storage.save_graph(os.path.basename(file_path), png_bytes)
            if stored_url != file_path and os.path.exists(file_path):
                os.remove(file_path)

        return GraphToolResult(
            title=spec.title,
            vis_type=spec.type,
            image_path=stored_url,
            svg_content=svg_str,
            spec=spec,
        )
