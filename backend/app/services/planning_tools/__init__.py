from typing import Optional

from app.agents.orchestrator.context_selector import IContextSelector
from app.providers.research.research_provider import IResearchProvider, ResearchProvider
from app.services.planning_tools.academic_search_tool import AcademicLiteratureSearchTool
from app.services.planning_tools.base_tool import IPlanningTool, ToolRegistry, ToolResult
from app.services.planning_tools.citation_enricher_tool import CitationMetadataEnricherTool
from app.services.planning_tools.section_evidence_tool import SectionEvidenceTool
from app.services.planning_tools.web_concept_tool import WebConceptSearchTool


def build_default_tool_registry(
    research_provider: Optional[IResearchProvider] = None,
    context_selector: Optional[IContextSelector] = None,
    web_search_enabled: Optional[bool] = None,
) -> ToolRegistry:
    """Factory wiring the standard deterministic planning tools with shared providers."""
    shared_research = research_provider or ResearchProvider()
    return ToolRegistry(
        tools=[
            AcademicLiteratureSearchTool(research_provider=shared_research),
            WebConceptSearchTool(enabled=web_search_enabled),
            SectionEvidenceTool(context_selector=context_selector),
            CitationMetadataEnricherTool(research_provider=shared_research),
        ]
    )


__all__ = [
    "AcademicLiteratureSearchTool",
    "CitationMetadataEnricherTool",
    "IPlanningTool",
    "SectionEvidenceTool",
    "ToolRegistry",
    "ToolResult",
    "WebConceptSearchTool",
    "build_default_tool_registry",
]
