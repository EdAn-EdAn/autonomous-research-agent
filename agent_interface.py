"""
Sanitized interface specification for the Self-Correcting Research Agent.

Defines the structured event stream, tool schema, and Draft -> Critique -> Revision
loop contract without embedding live credentials or deployment secrets.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Generator, List, Literal, Optional, Protocol

StageName = str  # "draft" | "critique_<i>" | "revision_<i>"
EventType = Literal[
    "stage_start",
    "search_start",
    "search_done",
    "stage_done",
    "complete",
    "error",
]

DEFAULT_MODEL = "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free"
DEFAULT_REFINEMENT_ROUNDS = 3
MAX_TOOL_ROUNDS = 4
MAX_REFINEMENT_ROUNDS = 6


@dataclass(frozen=True)
class AgentConfig:
    """Runtime configuration resolved from environment variables."""

    openrouter_api_key: str
    tavily_api_key: str
    model: str = DEFAULT_MODEL
    n_refinement_rounds: int = DEFAULT_REFINEMENT_ROUNDS
    max_tool_rounds: int = MAX_TOOL_ROUNDS


@dataclass(frozen=True)
class StreamEvent:
    """Structured SSE-compatible event yielded by the research loop."""

    type: EventType
    stage: Optional[StageName] = None
    query: Optional[str] = None
    result: Optional[str] = None
    content: Optional[str] = None
    message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"type": self.type}
        if self.stage is not None:
            payload["stage"] = self.stage
        if self.query is not None:
            payload["query"] = self.query
        if self.result is not None:
            payload["result"] = self.result
        if self.content is not None:
            payload["content"] = self.content
        if self.message is not None:
            payload["message"] = self.message
        return payload


TAVILY_SEARCH_TOOL: Dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Searches the live internet to verify facts.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"}
            },
            "required": ["query"],
        },
    },
}


class SearchBackend(Protocol):
    """Protocol for live web verification backends (e.g., Tavily advanced search)."""

    def search(self, query: str, max_results: int = 5) -> str:
        """Execute a web query and return a compact text summary."""
        ...


class ResearchAgentInterface(Protocol):
    """Public streaming contract for the Draft -> Critique -> Revision loop."""

    def stream_answer(
        self,
        messages: List[Dict[str, Any]],
        max_tool_rounds: int = MAX_TOOL_ROUNDS,
    ) -> Generator[Dict[str, Any], None, None]:
        """Drive one model turn to completion, resolving tool calls."""
        ...

    def research_and_refine_stream(
        self,
        question: str,
        rounds: int = DEFAULT_REFINEMENT_ROUNDS,
    ) -> Generator[Dict[str, Any], None, None]:
        """Yield stage_start, search_start/done, stage_done, and complete events."""
        ...
