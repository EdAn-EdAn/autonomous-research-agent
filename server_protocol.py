"""
Sanitized HTTP & Server-Sent Events (SSE) protocol specification.

Documents the Flask endpoints (`GET /`, `GET /api/ask`), query validation,
round clamping (`0 <= rounds <= 6`), and SSE framing (`data: <json>\\n\\n`).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Dict, Iterable, Tuple

SSE_MIME_TYPE = "text/event-stream"
SSE_HEADERS: Dict[str, str] = {
    "Cache-Control": "no-cache",
    "X-Accel-Buffering": "no",
}


@dataclass(frozen=True)
class AskRequest:
    """Validated query parameters for `GET /api/ask`."""

    question: str
    rounds: int = 3

    @classmethod
    def from_query_params(
        cls,
        raw_question: str,
        raw_rounds: str | None = None,
        default_rounds: int = 3,
    ) -> Tuple["AskRequest | None", Tuple[Dict[str, str], int] | None]:
        question = raw_question.strip()
        if not question:
            return None, ({"error": "Missing 'question' parameter."}, 400)

        try:
            rounds = int(raw_rounds) if raw_rounds is not None else default_rounds
        except ValueError:
            rounds = default_rounds

        rounds = max(0, min(rounds, 6))
        return cls(question=question, rounds=rounds), None


def format_sse_frame(event: Dict[str, object]) -> str:
    """Serialize a structured agent event into an SSE wire frame."""
    return f"data: {json.dumps(event)}\n\n"


def stream_sse_frames(events: Iterable[Dict[str, object]]) -> Iterable[str]:
    """Wrap an event generator with exception-safe SSE error framing."""
    try:
        for event in events:
            yield format_sse_frame(event)
    except Exception as exc:  # surface backend errors to the UI
        yield format_sse_frame({"type": "error", "message": str(exc)})
