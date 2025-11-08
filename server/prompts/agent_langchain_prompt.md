# Prompt: Create/Extend a LangChain Agent (Guardrailed)

You are generating code for the repository structured like this backend:
- Central settings: `app/config.py` (loads `config/settings.yaml` + env overrides)
- Agent entry: `app/agents/langchain_agent.py` (async `run_langchain_agent`)
- Guardrails: `safe_mode`, `input_max_chars`, `max_output_chars`, `timeout_s`, `blocked_patterns`, `allowed_models`

Task:
- Create or extend a LangChain-based agent function: `async def run_<name>_agent(user_input: str, config: dict) -> dict`.
- Use centralized settings from `app/config.py` and merge per-request overrides in `config`.
- Enforce guardrails: input length, blocklist, allowed_models, timeout via `asyncio.wait_for`, output truncation.
- Return shape:
  - On success: `{ "output": <string>, "model": <model_name>, "warning"?: <string> }`
  - On failure (safe mode): `{ "error": <string> }`

Placeholders to replace:
- <AGENT_NAME>
- <DEFAULT_PROMPT>
- <DEFAULT_MODEL>

Implementation notes:
- Prefer modern LangChain components (e.g., `langchain_core`, `langchain-openai`).
- The code must run even without provider keys: implement a mock fallback.
- Keep imports at top of file; use async methods (`ainvoke`).
- Add unit-friendly structure (pure functions where possible).
