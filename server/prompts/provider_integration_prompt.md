# Prompt: Integrate a New Model Provider

Context:
- LangChain agent lives in `app/agents/langchain_agent.py` and uses settings from `app/config.py`.
- Guardrails: `safe_mode`, `input_max_chars`, `max_output_chars`, `timeout_s`, `allowed_models`.

Task:
- Integrate a provider (e.g., Anthropic, Azure OpenAI) by adding a new code path while keeping the mock fallback.
- Respect the config model name and allowlist, and wire credentials via environment variables.
- Expose per-request overrides (`model`, `temperature`, timeouts) similar to the OpenAI path.

Acceptance:
- Agent works when credentials are present and gracefully degrades to mock otherwise.
- README and `.env.example` updated with provider-specific keys.

Replace:
- <PROVIDER_NAME>
- <ENV_VARS>
- <LangChainClass>
