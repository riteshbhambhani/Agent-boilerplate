# FastAPI Backend Template

This repository provides a template for building a FastAPI backend with configurable streaming capabilities, modular code structure, and integrated tools for AI development.

## Features
- FastAPI framework
- Configurable streaming capabilities
- Modular code structure with Langchain and Langraph agents
- FastMCP 2 MCP tools integration
- Configurable logging

## Requirements
- Python 3.8+
- FastAPI
- Langchain
- Langraph
- FastMCP

## Setup Instructions
1. Clone the repository:
   ```bash
   git clone <repository_url>
   cd <repository_name>
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure the logging settings in `config/logging.yaml` as needed.
4. Run the application:
   ```bash
   uvicorn app.main:app --reload
   ```

## AGENT.md
This file contains information about the agents used in the application, including their configurations and usage examples.

## Directory Structure
```
<repository_name>/
├── app/
│   ├── main.py
│   ├── agents/
│   ├── models/
│   ├── routes/
│   └── utils/
├── config/
│   ├── logging.yaml
│   └── settings.yaml
└── requirements.txt
```

## Configuration

- Logging configuration file: `config/logging.yaml`
  - Configure log level, rotation, and the output directory.
  - By default, logs are written to `logs/app.log`. Create the `logs/` directory if it doesn't exist.
- Application settings: `config/settings.yaml` (placeholder). You can also use environment variables via a `.env` file.

### Example `.env`
```
# Server
HOST=0.0.0.0
PORT=8000

# Streaming
STREAMING_ENABLED=true
STREAM_CHUNK_DELAY_MS=100

# Logging
LOG_LEVEL=INFO
LOG_DIR=logs
LOG_FILE=app.log
```

## Providers (OpenAI via `langchain-openai`)

To enable real LLM calls for the LangChain agent, install the provider package (already listed in `requirements.txt`) and set the environment variable:

```
OPENAI_API_KEY=your_openai_api_key_here
```

If not configured, the agent will safely fall back to a mock response so the app still runs.

## Running the App

Using Uvicorn (recommended for development):

```bash
uvicorn app.main:app --reload --host ${HOST:-0.0.0.0} --port ${PORT:-8000}
```

On Windows PowerShell:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Endpoints

- `GET /` — Sanity check root.
- `GET /health` — Readiness checks for LangChain, LangGraph, and MCP tools.
- `GET /stream` — Server-Sent Events (SSE) streaming endpoint. Toggle via `STREAMING_ENABLED`.
- `POST /agents/langchain/run` — Execute the LangChain agent with optional overrides.
- `POST /agents/langraph/run` — Execute a LangGraph workflow with optional overrides.
- `POST /mcp/tools/<tool_name>` — Invoke an MCP tool (e.g., `tool_a`, `tool_b`).
 - `POST /agents/summarize/run` — Worked example built on the LangChain agent.
 - `POST /agents/mini/run` — Worked example mini LangGraph workflow.

## Logging

Logs are configured to write to a dedicated `logs/` folder with a configurable file name and level.

Edit `config/logging.yaml` to change formatters/handlers. Example snippet:

```yaml
version: 1
formatters:
  standard:
    format: "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
handlers:
  file:
    class: logging.handlers.RotatingFileHandler
    level: INFO
    formatter: standard
    filename: logs/app.log
    maxBytes: 10485760
    backupCount: 5
loggers:
  uvicorn.error:
    level: INFO
    handlers: [file]
    propagate: no
root:
  level: INFO
  handlers: [file]
```

## Agents

- LangChain: Foundation for LLM-powered chains/agents. You will implement your chains in `app/agents/langchain_agent.py`.
- LangGraph: Graph-based orchestration on top of LangChain. Place workflows in `app/agents/langraph_agent.py`.

Both agents can be wired to FastAPI routes under `app/routers/agents.py`.

### Agent Overrides (Guardrails & Config)

You can pass per-request overrides to fine-tune guardrails and behavior. Common fields include:

- `safe_mode` (bool): If true, block on violations instead of continuing.
- `timeout_s` (int): Max seconds to run a request.
- `input_max_chars`/`max_output_chars` (int): Input/output length limits.
- `blocked_patterns` (list[str]): Blocklisted substrings in inputs.

LangChain-specific:
- `model` (str), `temperature` (float), `allowed_models` (list[str]).

LangGraph-specific:
- `max_steps` (int): Number of graph steps to run.

Example: LangChain run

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

Example: LangGraph run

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

## MCP Tools (FastMCP)

This template targets two MCP tools that will be exposed over FastAPI. Suggested structure:

```
app/tools/
├── __init__.py
├── mcp_tool_a.py
└── mcp_tool_b.py
```

Each tool should implement a small interface (e.g., `run(payload: dict) -> dict`) and be invokable via routes, e.g. `POST /mcp/tools/<tool_name>`.

## Development Workflow

- Create and activate a virtual environment.
- Install dependencies with `pip install -r requirements.txt`.
- Start the server with `uvicorn app.main:app --reload`.
- Add routers to `app/main.py` and keep endpoints in `app/routers/` for modularity.
- Add agent code in `app/agents/` and import them where needed.
- Keep configuration in `config/` and secrets in `.env`.

## Code Generation Templates

Reusable prompt templates are available under `prompts/` to streamline adding new components:

- `prompts/agent_langchain_prompt.md` — generate or extend LangChain agents with guardrails.
- `prompts/langgraph_workflow_prompt.md` — create LangGraph workflows with bounded steps.
- `prompts/mcp_tool_prompt.md` — scaffold new MCP tools compatible with `app/routers/mcp.py`.
- `prompts/router_prompt.md` — add new FastAPI routers/endpoints.
- `prompts/provider_integration_prompt.md` — integrate additional model providers.

See `prompts/README.md` for instructions.

## Worked Example: Summarize Agent

The repo includes a ready-to-use summarizer that reuses LangChain guardrails and provider plumbing.

Endpoint: `POST /agents/summarize/run`

Example:

```bash
curl -X POST http://localhost:8000/agents/summarize/run \
  -H 'Content-Type: application/json' \
  -d '{
    "input": "Transformers are deep learning models that adopt the mechanism of self-attention.",
    "overrides": { "max_output_chars": 280 }
  }'
```

Implementation:
- Handler: `app/routers/agents.py` (`run_summarize`)
- Logic: `app/agents/summarize_agent.py` delegates to `run_langchain_agent` with a summarization prompt

## Worked Example: Mini LangGraph Workflow

A minimal LangGraph example with two nodes: keyword extraction and short summary generation.

Endpoint: `POST /agents/mini/run`

Example:

```bash
curl -X POST http://localhost:8000/agents/mini/run \
  -H 'Content-Type: application/json' \
  -d '{
    "input": "Transformers use self-attention to capture long-range dependencies efficiently.",
    "overrides": { "max_steps": 2, "max_output_chars": 200 }
  }'
```

Implementation:
- Handler: `app/routers/agents.py` (`run_mini`)
- Logic: `app/agents/mini_workflow.py` builds a tiny `StateGraph` and returns a short summary

## Troubleshooting

- If logs are not written, ensure the `logs/` folder exists and the process has write permissions.
- If streaming appears to hang, confirm `STREAMING_ENABLED=true` and that the client supports SSE.
- Import errors for LangChain/LangGraph typically indicate missing or incompatible versions; re-install from `requirements.txt`.

## Notes

This template is a scaffold. Some endpoints are placeholders in the README to guide how to extend the project. Refer to `AGENT.md` for deeper guidance on building and wiring agents.
