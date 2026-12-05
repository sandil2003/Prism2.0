import io
import math
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
from abc import ABC, abstractmethod
from typing import Dict, Tuple, Optional

from app.schemas.schemas import VisualizationSpec
from app.core.logging import logger


class IVisualizationRenderer(ABC):
    """Strategy interface for rendering academic paper visualizations."""

    @abstractmethod
    def render(self, spec: VisualizationSpec, file_path: str) -> Tuple[str, str]:
        """
        Renders the visualization specification into PNG file and SVG markup.
        Returns: (image_path, svg_content)
        """
        pass


class BaseVisualizationRenderer(IVisualizationRenderer, ABC):
    """Abstract base renderer providing common matplotlib plotting utilities and safe styles."""

    DARK_THEME_BG = '#0f172a'  # Dark slate background
    DARK_THEME_AXIS = '#1e293b'
    PRIMARY_COLOR = '#38bdf8'
    TEXT_COLOR = '#f8fafc'
    MUTED_COLOR = '#94a3b8'
    GRID_COLOR = '#475569'

    def _export_figure(self, fig: plt.Figure, file_path: str) -> Tuple[str, str]:
        """Saves figure to disk as PNG and converts to SVG string."""
        plt.tight_layout()
        plt.savefig(file_path, format='png', bbox_inches='tight', facecolor=fig.get_facecolor())

        svg_io = io.StringIO()
        plt.savefig(svg_io, format='svg', bbox_inches='tight', facecolor=fig.get_facecolor())
        svg_str = svg_io.getvalue()
        plt.close(fig)

        return file_path, svg_str


class FunctionPlotRenderer(BaseVisualizationRenderer):
    """Concrete strategy for rendering continuous mathematical function curves."""

    def render(self, spec: VisualizationSpec, file_path: str) -> Tuple[str, str]:
        fig, ax = plt.subplots(figsize=(6, 3.5), dpi=150)
        fig.patch.set_facecolor(self.DARK_THEME_BG)
        ax.set_facecolor(self.DARK_THEME_AXIS)

        x_min, x_max = spec.x_range if spec.x_range and len(spec.x_range) == 2 else (-6.0, 6.0)
        x = np.linspace(x_min, x_max, 300)

        expr = spec.expression or "1 / (1 + exp(-x))"
        y = self._safe_eval_math(expr, x)

        ax.plot(x, y, color=self.PRIMARY_COLOR, linewidth=2.5, label=spec.title)
        ax.axhline(0, color='#64748b', linestyle='--', linewidth=0.8)
        ax.axvline(0, color='#64748b', linestyle='--', linewidth=0.8)

        ax.set_title(spec.title, color=self.TEXT_COLOR, fontsize=12, fontweight='bold', pad=10)
        ax.set_xlabel(spec.x_label or "x", color='#cbd5e1', fontsize=10)
        ax.set_ylabel(spec.y_label or "f(x)", color='#cbd5e1', fontsize=10)
        ax.tick_params(colors=self.MUTED_COLOR, labelsize=9)
        ax.grid(True, linestyle=':', alpha=0.3, color=self.GRID_COLOR)

        if spec.is_conceptual:
            ax.text(0.02, 0.92, "[CONCEPTUAL GRAPH]", transform=ax.transAxes, color='#fbbf24', fontsize=8, fontweight='bold')

        return self._export_figure(fig, file_path)

    @staticmethod
    def _safe_eval_math(expr: str, x: np.ndarray) -> np.ndarray:
        try:
            expr_clean = expr.replace("^", "**")
            expr_clean = expr_clean.replace("exp", "np.exp")
            expr_clean = expr_clean.replace("log", "np.log")
            expr_clean = expr_clean.replace("sin", "np.sin")
            expr_clean = expr_clean.replace("cos", "np.cos")
            expr_clean = expr_clean.replace("sqrt", "np.sqrt")
            safe_scope = {"np": np, "x": x, "abs": np.abs}
            y = eval(expr_clean, {"__builtins__": None}, safe_scope)
            if isinstance(y, (int, float)):
                y = np.full_like(x, y)
            return y
        except Exception as e:
            logger.warning(f"Math evaluation fallback for expression '{expr}': {e}")
            return 1.0 / (1.0 + np.exp(-x))


class ProbabilityDistributionRenderer(FunctionPlotRenderer):
    """Concrete strategy for rendering statistical probability distributions."""

    def render(self, spec: VisualizationSpec, file_path: str) -> Tuple[str, str]:
        fig, ax = plt.subplots(figsize=(6, 3.5), dpi=150)
        fig.patch.set_facecolor(self.DARK_THEME_BG)
        ax.set_facecolor(self.DARK_THEME_AXIS)

        x_min, x_max = spec.x_range if spec.x_range and len(spec.x_range) == 2 else (-4.0, 4.0)
        x = np.linspace(x_min, x_max, 300)

        expr = spec.expression or "exp(-0.5 * x**2) / sqrt(2 * 3.14159)"
        y = self._safe_eval_math(expr, x)

        ax.plot(x, y, color='#a78bfa', linewidth=2.5, label=spec.title)
        ax.fill_between(x, 0, y, color='#a78bfa', alpha=0.25)
        ax.axhline(0, color='#64748b', linestyle='--', linewidth=0.8)

        ax.set_title(spec.title, color=self.TEXT_COLOR, fontsize=12, fontweight='bold', pad=10)
        ax.set_xlabel(spec.x_label or "Random Variable (X)", color='#cbd5e1', fontsize=10)
        ax.set_ylabel(spec.y_label or "P(X)", color='#cbd5e1', fontsize=10)
        ax.tick_params(colors=self.MUTED_COLOR, labelsize=9)
        ax.grid(True, linestyle=':', alpha=0.3, color=self.GRID_COLOR)

        return self._export_figure(fig, file_path)


class ConceptualDiagramRenderer(BaseVisualizationRenderer):
    """Concrete strategy for rendering block diagrams and semantic conceptual graphs."""

    def render(self, spec: VisualizationSpec, file_path: str) -> Tuple[str, str]:
        fig, ax = plt.subplots(figsize=(7, 3.5), dpi=150)
        fig.patch.set_facecolor(self.DARK_THEME_BG)
        ax.set_facecolor(self.DARK_THEME_AXIS)
        ax.axis('off')

        default_nodes = ["Input x", "Transformation F(x)", "Addition (+)", "Output y"]
        nodes = (
            spec.nodes_and_edges.get("nodes", default_nodes)
            if spec.nodes_and_edges
            else default_nodes
        )

        n_count = len(nodes)
        x_coords = np.linspace(0.1, 0.9, n_count)
        y_coords = [0.5] * n_count

        for idx, (node, x_pos, y_pos) in enumerate(zip(nodes, x_coords, y_coords)):
            box = dict(boxstyle='round,pad=0.5', facecolor='#0284c7', edgecolor=self.PRIMARY_COLOR, alpha=0.9)
            ax.text(x_pos, y_pos, node, ha='center', va='center', color='#ffffff', fontweight='bold', fontsize=9, bbox=box)
            if idx < n_count - 1:
                ax.annotate(
                    "",
                    xy=(x_coords[idx+1] - 0.08, y_pos),
                    xytext=(x_pos + 0.08, y_pos),
                    arrowprops=dict(arrowstyle="->", color=self.PRIMARY_COLOR, lw=2)
                )

        ax.set_title(f"{spec.title} (Conceptual Flow)", color=self.TEXT_COLOR, fontsize=12, fontweight='bold', pad=15)
        return self._export_figure(fig, file_path)


class VisualizationRendererFactory:
    """Factory for obtaining polymorphic visualization renderers."""

    _registry: Dict[str, IVisualizationRenderer] = {
        "function": FunctionPlotRenderer(),
        "probability_distribution": ProbabilityDistributionRenderer(),
        "conceptual": ConceptualDiagramRenderer(),
        "data_flow": ConceptualDiagramRenderer(),
    }

    @classmethod
    def register_renderer(cls, spec_type: str, renderer: IVisualizationRenderer) -> None:
        """Register a new rendering strategy for extensibility (Open-Closed Principle)."""
        cls._registry[spec_type.lower()] = renderer

    @classmethod
    def get_renderer(cls, spec_type: str) -> IVisualizationRenderer:
        """Retrieve appropriate renderer strategy with fallback to FunctionPlotRenderer."""
        return cls._registry.get(spec_type.lower(), cls._registry["function"])
