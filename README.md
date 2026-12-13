<p align="center">
  <img src="hero_banner.svg" alt="Field Draft — Self-Correcting Research Agent" width="100%" />
</p>

# Field Draft — Self-Correcting Research Agent

A streaming **Draft → Critique → Revision** research agent built on **Flask**, **OpenRouter** (`openai` SDK), and **Tavily** live web search, paired with a zero-build vanilla HTML/CSS/JS frontend that renders every stage and search query in real time over **Server-Sent Events (SSE)**.

> [!NOTE]
> This showcase repository publishes the sanitized Python interfaces (`agent_interface.py`, `server_protocol.py`), JSON SSE trace schema (`trace_schema.json`), architectural bounds (`benchmark_summary.json`), and visual explainers. No API keys, `.env` secrets, or personal paths are included.

---

## Architecture Explainer (4:3 Ligne-Claire Demo)

<p align="center">
  <a href="explainer_demo.mp4"><img src="explainer_preview.gif" width="85%" alt="Click to watch full 1280x960 explainer_demo.mp4" /></a>
</p>

*Click the preview above to open [`explainer_demo.mp4`](explainer_demo.mp4) (1280×960 @ 30fps, 45.17s, muxed with beat-synced handpan audio).*

---

## System Architecture

<p align="center">
  <img src="architecture_diagram.svg" alt="System Architecture Diagram" width="100%" />
</p>

### How the Pipeline Works

1. **Browser Client (`static/index.html`):**
   - Submits a question and refinement `rounds` (`0` to `6`, default `3`) via `EventSource` to `GET /api/ask`.
   - Renders a live vertical timeline with expandable **search chips** (`search_start` → `search_done`) for every Tavily query executed during each stage.
2. **Flask SSE Server (`server_protocol.py`):**
   - `GET /api/ask` validates `question`, clamps `rounds` to `[0, 6]`, checks `OPENROUTER_API_KEY` and `TAVILY_API_KEY`, and streams `text/event-stream` with `Cache-Control: no-cache` and `X-Accel-Buffering: no`.
   - Wraps the generator in an exception boundary so backend errors surface cleanly as `{"type": "error", "message": "..."}` events.
3. **Self-Correction Loop (`agent_interface.py`):**
   - **`draft` stage:** Calls `stream_answer(messages, max_tool_rounds=4)` with the `web_search` tool (`Tavily` `search_depth="advanced"`, `max_results=5`, `include_answer=True`, `timeout=20s`).
   - **`critique_i` & `revision_i` stages (`i = 1..rounds`):** Prompts the model to audit its previous answer for unverified claims or missing context, re-query `web_search` if uncertain, and rewrite a corrected answer.
   - Emits `{"type": "complete", "content": ...}` once all `1 + 2 * rounds` stages finish.

---

## Stage Scaling & Guardrails

<p align="center">
  <img src="latency_metrics.svg" alt="Stage Scaling and Guardrail Bounds" width="100%" />
</p>

| Parameter | Value | Enforced In |
| :--- | :--- | :--- |
| Default Model | `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | `agent_interface.py` (`AGENT_MODEL`) |
| Default Refinement Rounds | `3` (7 total stages) | `agent_interface.py` (`AGENT_ROUNDS`) |
| Server Round Cap | `0 <= rounds <= 6` (max 13 stages) | `server_protocol.py` (`AskRequest`) |
| Max Tool Rounds / Stage | `4` (+ 1 tool-free fallback turn) | `agent_interface.py` (`MAX_TOOL_ROUNDS`) |
| Tavily Search Budget | `max_results=5`, `400` chars/result, `20s` timeout | `agent_interface.py` |
| SSE Event Types | `stage_start`, `search_start`, `search_done`, `stage_done`, `complete`, `error` | `trace_schema.json` |

---

## Repository Contents

- [`agent_interface.py`](agent_interface.py) — Sanitized `AgentConfig`, `StreamEvent`, `TAVILY_SEARCH_TOOL`, `SearchBackend`, and `ResearchAgentInterface` contracts.
- [`server_protocol.py`](server_protocol.py) — Sanitized `AskRequest` validation, `rounds` clamping, and SSE wire-frame helpers.
- [`trace_schema.json`](trace_schema.json) — JSON Schema (Draft 2020-12) for all 6 SSE event payloads.
- [`benchmark_summary.json`](benchmark_summary.json) — Observed stage scaling, server limits, and stack configuration.
- [`requirements.txt`](requirements.txt) — Python dependencies (`flask>=3.0`, `openai>=1.30`, `requests>=2.31`, `python-dotenv>=1.0`).
- [`.env.example`](.env.example) — Template for `OPENROUTER_API_KEY`, `TAVILY_API_KEY`, `AGENT_MODEL`, and `AGENT_ROUNDS`.
- [`hero_banner.svg`](hero_banner.svg), [`architecture_diagram.svg`](architecture_diagram.svg), [`latency_metrics.svg`](latency_metrics.svg) — Pure vector diagrams.
- [`explainer_demo.mp4`](explainer_demo.mp4) & [`explainer_preview.gif`](explainer_preview.gif) — 4:3 Ligne-Claire architecture explainer and inline preview.
