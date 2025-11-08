# Code Generation Prompts

This folder contains reusable prompt templates to help you generate consistent code for this repository.

Templates:
- agent_langchain_prompt.md — Create or extend a LangChain agent with guardrails and configurability.
- langgraph_workflow_prompt.md — Create or extend a LangGraph workflow with bounded steps and timeouts.
- mcp_tool_prompt.md — Create a new MCP tool that follows the async `run(payload)` interface.
- router_prompt.md — Add new FastAPI routers/endpoints wired into `app/main.py`.
- provider_integration_prompt.md — Integrate new model providers into agents following project conventions.

How to use:
- Copy a template into your prompt window and replace the PLACEHOLDERS with your specific details (names, inputs, outputs).
- Keep guardrails and configurability consistent with `app/config.py` and `.env.example`.
- After generating code, place files under `app/agents/`, `app/routers/`, or `app/tools/` and wire into the app.
