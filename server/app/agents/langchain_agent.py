import asyncio
from typing import Any, Dict

from app.config import load_settings
import logging
import time


def _violates_blocklist(text: str, blocked_patterns: list[str]) -> bool:
    lowered = text.lower()
    return any(pat.lower() in lowered for pat in blocked_patterns if pat)


def _truncate(text: str, max_chars: int) -> str:
    if max_chars and len(text) > max_chars:
        return text[: max_chars - 3] + "..."
    return text


# Guardrailed, async-friendly shim that uses LangChain if available; otherwise returns a mock.
async def run_langchain_agent(user_input: str, config: Dict[str, Any]) -> Dict[str, Any]:
    logger = logging.getLogger(__name__)
    settings = load_settings()
    common = settings["agents"]["common"]
    lc = settings["agents"]["langchain"]

    # Merge overrides from request config
    model_name = str(config.get("model", lc.get("model")))
    temperature = float(config.get("temperature", lc.get("temperature", 0)))
    timeout_s = int(config.get("timeout_s", common.get("timeout_s", 30)))
    safe_mode = bool(config.get("safe_mode", common.get("safe_mode", True)))
    input_max = int(config.get("input_max_chars", common.get("input_max_chars", 4000)))
    output_max = int(config.get("max_output_chars", common.get("max_output_chars", 4000)))
    blocked = list(config.get("blocked_patterns", common.get("blocked_patterns", [])))
    allowed_models = list(config.get("allowed_models", lc.get("allowed_models", [])))

    t0 = time.perf_counter()
    logger.info(
        "LC agent start len(input)=%s overrides=%s",
        len(user_input),
        {k: v for k, v in config.items() if k in {"model", "temperature", "timeout_s"}},
    )

    # Input validation
    if len(user_input) > input_max:
        msg = f"Input too long: {len(user_input)}>{input_max} characters"
        if safe_mode:
            logger.info("LC agent blocked: %s", msg)
            return {"error": msg}
        # else proceed but note warning
        warning = msg
    else:
        warning = None

    if _violates_blocklist(user_input, blocked):
        msg = "Input contains blocked content"
        if safe_mode:
            logger.info("LC agent blocked by blocklist")
            return {"error": msg}
        warning = (warning + "; ") if warning else ""
        warning += msg

    if allowed_models and model_name not in allowed_models:
        msg = f"Model '{model_name}' not in allowed list"
        if safe_mode:
            logger.info("LC agent blocked: model not allowed model=%s", model_name)
            return {"error": msg}
        warning = (warning + "; ") if warning else ""
        warning += msg

    async def _run_chain() -> str:
        try:
            from langchain_core.prompts import PromptTemplate  # type: ignore
            from langchain_openai import ChatOpenAI  # type: ignore

            prompt = PromptTemplate.from_template(
                "You are a helpful assistant. Answer briefly. Question: {q}"
            )
            llm = ChatOpenAI(model=model_name, temperature=temperature)
            chain = prompt | llm
            logger.info("LC provider path model=%s temperature=%s", model_name, temperature)
            resp = await chain.ainvoke({"q": user_input})
            content = getattr(resp, "content", str(resp))
            return content
        except Exception as e:
            # Fallback: no providers/keys or import error
            logger.info("LC mock path due to error: %s", e)
            return f"[mock-langchain] echo: {user_input} ({e})"

    try:
        content = await asyncio.wait_for(_run_chain(), timeout=timeout_s)
    except asyncio.TimeoutError:
        duration_ms = int((time.perf_counter() - t0) * 1000)
        logger.info("LC agent timeout after %ss duration_ms=%s", timeout_s, duration_ms)
        return {"error": f"Timed out after {timeout_s}s"}

    content = _truncate(content, output_max)
    result: Dict[str, Any] = {"output": content, "model": model_name}
    if warning:
        result["warning"] = warning
    duration_ms = int((time.perf_counter() - t0) * 1000)
    logger.info(
        "LC agent done model=%s out_len=%s warning=%s",
        model_name,
        len(content),
        bool(warning),
    )
    logger.info("LC agent duration_ms=%s", duration_ms)
    return result
