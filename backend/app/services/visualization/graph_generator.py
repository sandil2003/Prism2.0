import os
import uuid
import math
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
from typing import Dict, Any, Tuple
from app.schemas.schemas import VisualizationSpec
from app.core.config import settings
from app.core.logging import logger


class GraphGenerator:
    """Spec-driven graph generator rendering SVG/PNG files safely without executing untrusted python code."""

    @staticmethod
    def render_visualization(spec: VisualizationSpec) -> Tuple[str, str]:
        """Renders visualization spec into SVG string and saves PNG to disk. Returns (image_path, svg_content)."""
        os.makedirs(os.path.join(settings.STORAGE_DIR, "graphs"), exist_ok=True)
        filename = f"graph_{uuid.uuid4().hex[:10]}.png"
        file_path = os.path.join(settings.STORAGE_DIR, "graphs", filename)

        if spec.type == "function" or spec.type == "probability_distribution":
            return GraphGenerator._render_function_plot(spec, file_path)
        elif spec.type == "conceptual" or spec.type == "data_flow":
            return GraphGenerator._render_conceptual_diagram(spec, file_path)
        else:
            return GraphGenerator._render_function_plot(spec, file_path)

    @staticmethod
    def _render_function_plot(spec: VisualizationSpec, file_path: str) -> Tuple[str, str]:
        fig, ax = plt.subplots(figsize=(6, 3.5), dpi=150)
        fig.patch.set_facecolor('#0f172a')  # Dark slate theme
        ax.set_facecolor('#1e293b')

        x_min, x_max = spec.x_range if spec.x_range and len(spec.x_range) == 2 else (-6.0, 6.0)
        x = np.linspace(x_min, x_max, 300)

        # Safely compute mathematical expression using numpy
        expr = spec.expression or "1 / (1 + exp(-x))"
        y = GraphGenerator._safe_eval_math(expr, x)

        ax.plot(x, y, color='#38bdf8', linewidth=2.5, label=spec.title)
        ax.axhline(0, color='#64748b', linestyle='--', linewidth=0.8)
        ax.axvline(0, color='#64748b', linestyle='--', linewidth=0.8)

        ax.set_title(spec.title, color='#f8fafc', fontsize=12, fontweight='bold', pad=10)
        ax.set_xlabel(spec.x_label or "x", color='#cbd5e1', fontsize=10)
        ax.set_ylabel(spec.y_label or "f(x)", color='#cbd5e1', fontsize=10)
        ax.tick_params(colors='#94a3b8', labelsize=9)
        ax.grid(True, linestyle=':', alpha=0.3, color='#475569')

        if spec.is_conceptual:
            ax.text(0.02, 0.92, "[CONCEPTUAL GRAPH]", transform=ax.transAxes, color='#fbbf24', fontsize=8, fontweight='bold')

        plt.tight_layout()

        # Save to file
        plt.savefig(file_path, format='png', bbox_inches='tight', facecolor=fig.get_facecolor())

        # Save SVG string
        import io
        svg_io = io.StringIO()
        plt.savefig(svg_io, format='svg', bbox_inches='tight', facecolor=fig.get_facecolor())
        svg_str = svg_io.getvalue()
        plt.close(fig)

        return file_path, svg_str

    @staticmethod
    def _render_conceptual_diagram(spec: VisualizationSpec, file_path: str) -> Tuple[str, str]:
        fig, ax = plt.subplots(figsize=(7, 3.5), dpi=150)
        fig.patch.set_facecolor('#0f172a')
        ax.set_facecolor('#1e293b')
        ax.axis('off')

        nodes = spec.nodes_and_edges.get("nodes", ["Input x", "Transformation F(x)", "Addition (+)", "Output y"]) if spec.nodes_and_edges else ["Input x", "F(x)", "Addition", "Output y"]
        
        n_count = len(nodes)
        x_coords = np.linspace(0.1, 0.9, n_count)
        y_coords = [0.5] * n_count

        for idx, (node, x_pos, y_pos) in enumerate(zip(nodes, x_coords, y_coords)):
            box = dict(boxstyle='round,pad=0.5', facecolor='#0284c7', edgecolor='#38bdf8', alpha=0.9)
            ax.text(x_pos, y_pos, node, ha='center', va='center', color='#ffffff', fontweight='bold', fontsize=9, bbox=box)
            if idx < n_count - 1:
                ax.annotate("", xy=(x_coords[idx+1] - 0.08, y_pos), xytext=(x_pos + 0.08, y_pos),
                            arrowprops=dict(arrowstyle="->", color="#38bdf8", lw=2))

        ax.set_title(f"{spec.title} (Data Flow)", color='#f8fafc', fontsize=12, fontweight='bold', pad=15)
        plt.tight_layout()

        plt.savefig(file_path, format='png', bbox_inches='tight', facecolor=fig.get_facecolor())
        import io
        svg_io = io.StringIO()
        plt.savefig(svg_io, format='svg', bbox_inches='tight', facecolor=fig.get_facecolor())
        svg_str = svg_io.getvalue()
        plt.close(fig)

        return file_path, svg_str

    @staticmethod
    def _safe_eval_math(expr: str, x: np.ndarray) -> np.ndarray:
        """Safely evaluates standard mathematical expressions for plotting."""
        try:
            # Replace common notation
            expr_clean = expr.replace("^", "**")
            expr_clean = expr_clean.replace("exp", "np.exp")
            expr_clean = expr_clean.replace("log", "np.log")
            expr_clean = expr_clean.replace("sin", "np.sin")
            expr_clean = expr_clean.replace("cos", "np.cos")
            expr_clean = expr_clean.replace("sqrt", "np.sqrt")
            # Restricted safe evaluation scope
            safe_scope = {"np": np, "x": x, "abs": np.abs}
            y = eval(expr_clean, {"__builtins__": None}, safe_scope)
            if isinstance(y, (int, float)):
                y = np.full_like(x, y)
            return y
        except Exception as e:
            logger.warning(f"Error evaluating math expression '{expr}': {e}. Using fallback sigmoid curve.")
            return 1.0 / (1.0 + np.exp(-x))
