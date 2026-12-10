import os
import uuid
from typing import Tuple

from app.schemas.schemas import VisualizationSpec
from app.core.config import settings
from app.services.visualization.renderers import (
    IVisualizationRenderer,
    VisualizationRendererFactory,
    FunctionPlotRenderer,
    ProbabilityDistributionRenderer,
    ConceptualDiagramRenderer,
)

__all__ = [
    "GraphGenerator",
    "IVisualizationRenderer",
    "VisualizationRendererFactory",
    "FunctionPlotRenderer",
    "ProbabilityDistributionRenderer",
    "ConceptualDiagramRenderer",
]


class GraphGenerator:
    """
    Spec-driven graph generator rendering SVG/PNG files safely.
    Acts as a facade delegating polymorphic rendering to VisualizationRendererFactory.
    """

    @classmethod
    def render_visualization(cls, spec: VisualizationSpec) -> Tuple[str, str]:
        """
        Renders visualization spec into SVG string and saves PNG to disk.
        Returns: (image_path, svg_content)
        """
        os.makedirs(os.path.join(settings.STORAGE_DIR, "graphs"), exist_ok=True)
        filename = f"graph_{uuid.uuid4().hex[:10]}.png"
        file_path = os.path.join(settings.STORAGE_DIR, "graphs", filename)

        renderer = VisualizationRendererFactory.get_renderer(spec.type)
        return renderer.render(spec, file_path)
