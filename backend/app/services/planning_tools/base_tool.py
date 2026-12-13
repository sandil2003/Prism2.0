from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple


@dataclass(frozen=True)
class ToolResult:
    """Immutable value object returned by deterministic planning tools."""

    tool_name: str
    success: bool
    summary: str
    items: Tuple[Dict[str, Any], ...] = field(default_factory=tuple)
    error: Optional[str] = None


class IPlanningTool(ABC):
    """Strategy interface for zero-LLM deterministic tools executed from an ExecutionPlan."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique snake_case tool identifier exposed to PlannerAgent."""

    @property
    @abstractmethod
    def description(self) -> str:
        """Concise human-readable description telling PlannerAgent when to invoke this tool."""

    @abstractmethod
    async def execute(self, **kwargs: Any) -> ToolResult:
        """Execute the tool deterministically without invoking an LLM."""


class ToolRegistry:
    """Encapsulated registry of available planning tools (Open/Closed Principle)."""

    def __init__(self, tools: Optional[Iterable[IPlanningTool]] = None) -> None:
        self._tools: Dict[str, IPlanningTool] = {}
        for tool in tools or ():
            self.register(tool)

    def register(self, tool: IPlanningTool) -> None:
        self._tools[tool.name] = tool

    def get(self, name: str) -> Optional[IPlanningTool]:
        return self._tools.get(name)

    def list_tools(self) -> List[IPlanningTool]:
        return list(self._tools.values())

    def describe_for_planner(self) -> str:
        """Format registered tool names and descriptions for PlannerAgent's system prompt."""
        if not self._tools:
            return "- No external planning tools registered."
        return "\n".join(f"- `{t.name}`: {t.description}" for t in self._tools.values())
