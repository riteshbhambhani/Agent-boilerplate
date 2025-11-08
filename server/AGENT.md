# AGENT.md

## Langchain Agent

The Langchain agent is designed to handle complex workflows and data processing tasks. It integrates seamlessly with the FastAPI backend.

### Usage
- Initialize the agent with the necessary parameters.
- Use the agent to process requests and manage workflows.

## Langraph Agent

The Langraph agent is responsible for visualizing data and providing insights. It can be used in conjunction with the Langchain agent to enhance data processing capabilities.

### Usage
- Initialize the agent with the required configurations.
- Utilize the agent to generate visualizations based on processed data.

## Architecture Overview

This template exposes two agent entry points behind FastAPI routes and applies centralized configuration and guardrails.

- Code locations:
  - `app/agents/langchain_agent.py` — LangChain-based agent invocation with guardrails and timeouts.
  - `app/agents/langraph_agent.py` — LangGraph-based workflow execution with guardrails and timeouts.
  - `app/routers/agents.py` — API layer exposing `POST /agents/langchain/run` and `POST /agents/langraph/run` with typed overrides.
  - `app/config.py` — Settings loader merging `config/settings.yaml` with environment variables.
  - `app/routers/health.py` — Liveness/readiness checks for agents and MCP tools.

## Configuration & Guardrails

Centralized configuration is loaded by `app/config.py` from:

1. `config/settings.yaml` — base defaults.
2. Environment variables — override base values (see `.env.example`).

Common guardrail keys (under `agents.common`):

- `safe_mode` (bool): When true, hard-blocks on violations (length, blocked patterns, etc.).
- `input_max_chars` (int): Maximum input characters; excess is blocked (or warned if `safe_mode=false`).
- `max_output_chars` (int): Maximum output characters; responses are truncated to this length.
- `timeout_s` (int): Max seconds an agent run is allowed; exceeding returns a timeout error.
- `blocked_patterns` (list[str]): Substrings that cause blocked/warned inputs.

LangChain defaults (under `agents.langchain`):

- `model` (str): Default model name.
- `temperature` (float): Default sampling temperature.
- `allowed_models` (list[str]): If non-empty, restricts to these models.

LangGraph defaults (under `agents.langraph`):

- `max_steps` (int): Default number of steps for the example graph.

Environment variable equivalents are provided in `.env.example`, e.g. `AGENT_SAFE_MODE`, `AGENT_INPUT_MAX_CHARS`, `LC_MODEL`, `LANGRAPH_MAX_STEPS`, etc.

## API Schemas

Routes are defined in `app/routers/agents.py`.

- `POST /agents/langchain/run`
  - Body:
    - `input` (str) — the user text input.
    - `config` (object, optional) — base configuration object merged first.
    - `overrides` (LangChainOverrides, optional) — strongly-typed overrides merged last.
  - LangChainOverrides fields:
    - Common: `safe_mode`, `timeout_s`, `input_max_chars`, `max_output_chars`, `blocked_patterns`
    - LangChain: `model`, `temperature`, `allowed_models`

- `POST /agents/langraph/run`
  - Body:
    - `input` (str)
    - `config` (object, optional)
    - `overrides` (LangGraphOverrides, optional)
  - LangGraphOverrides fields:
    - Common: `safe_mode`, `timeout_s`, `input_max_chars`, `max_output_chars`, `blocked_patterns`
    - LangGraph: `max_steps`

Responses follow the pattern:

```json
{
  "result": {
    "output": "...",        // or
    "error": "...",         // mutually exclusive with output
    "warning": "...",       // present when safe_mode=false and guardrail violated
    "model": "...",         // for LangChain
    "steps": 3               // for LangGraph
  }
}
```

## Examples

LangChain:

```bash
curl -X POST http://localhost:8000/agents/langchain/run \
  -H 'Content-Type: application/json' \
  -d '{
    "input": "Explain transformers in one sentence.",
    "config": { "temperature": 0.2 },
    "overrides": {
      "safe_mode": true,
      "input_max_chars": 2000,
      "max_output_chars": 300,
      "timeout_s": 20,
      "blocked_patterns": ["secret", "password"],
      "allowed_models": ["gpt-4o-mini"],
      "model": "gpt-4o-mini"
    }
  }'
```

LangGraph:

```bash
curl -X POST http://localhost:8000/agents/langraph/run \
  -H 'Content-Type: application/json' \
  -d '{
    "input": "Summarize this dataset pipeline.",
    "overrides": {
      "safe_mode": true,
      "timeout_s": 15,
      "input_max_chars": 2000,
      "max_output_chars": 300,
      "max_steps": 3
    }
  }'
```

## Provider Setup (OpenAI via `langchain-openai`)

To enable real LLM calls for the LangChain agent, ensure `langchain-openai` is installed (see `requirements.txt`) and set:

```
OPENAI_API_KEY=your_openai_api_key_here
```

If not provided, the LangChain agent falls back to a mock response so the app remains runnable.

## Extension Guide

- Add new LangChain chains/agents:
  - Create modules under `app/agents/` and expose a coroutine like `async def run_x(input: str, config: dict) -> dict`.
  - Reuse `load_settings()` and guardrail helpers for consistency.
  - Wire new handlers in `app/routers/agents.py` with a typed `Overrides` model.

- Build larger LangGraph workflows:
  - Define nodes and state machines in `app/agents/langraph_agent.py` or new files.
  - Use `max_steps`-like configuration to bound execution.

- Add providers:
  - Install provider package (e.g., `langchain-openai`) and update agent code to instantiate the correct `Chat*` class.
  - Add environment variables to `.env.example` and defaults to `config/settings.yaml`.

## Testing & Observability

- Health checks: `GET /health` pings both agents and MCP tools with timeouts.
- Logging: configured via `config/logging.yaml` and written to `logs/app.log` by default.
- Local tests: use `curl` examples above or author Python tests using `httpx.AsyncClient` against the FastAPI app.

## Error Semantics

- Guardrail violations:
  - With `safe_mode=true`, the API returns `{ "result": { "error": "..." } }` and does not invoke the provider.
  - With `safe_mode=false`, the API attempts to continue and responds with `{ "warning": "..." }`.
- Timeouts: return `{ "error": "Timed out after <n>s" }`.
- Provider failures: return mock output (LangChain) or a degraded message (LangGraph) with an inline warning when possible.

## Versioning & Compatibility

- Dependencies are intentionally unpinned to track latest LangChain/LangGraph. If you need reproducibility, generate a lock file with `pip freeze > requirements.lock.txt`.
- LangGraph APIs can change; the example graph is minimal to reduce breakage risk.
