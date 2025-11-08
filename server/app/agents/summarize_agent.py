from typing import Any, Dict

from app.agents.langchain_agent import run_langchain_agent


async def run_summarize_agent(text: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Worked example: summarize input text concisely using the LangChain-backed agent.

    This reuses the guardrails, timeout, and provider plumbing implemented in
    run_langchain_agent by simply shaping the input prompt.
    """
    shaped = f"Summarize concisely in 1-2 sentences: {text}"
    # Delegate to the generic LC agent so we inherit guardrails and provider logic
    return await run_langchain_agent(shaped, config)
