import asyncio
from typing import Any, Dict

from app.config import load_settings
import logging
import time


def _truncate(text: str, max_chars: int) -> str:
    if max_chars and len(text) > max_chars:
        return text[: max_chars - 3] + "..."
    return text


async def run_langraph_workflow(user_input: str, config: Dict[str, Any]) -> Dict[str, Any]:
    logger = logging.getLogger(__name__)
    settings = load_settings()
    common = settings["agents"]["common"]
    lg = settings["agents"]["langraph"]

    # Overrides
    max_steps = int(config.get("max_steps", lg.get("max_steps", 3)))
    timeout_s = int(config.get("timeout_s", common.get("timeout_s", 30)))
    safe_mode = bool(config.get("safe_mode", common.get("safe_mode", True)))
    input_max = int(config.get("input_max_chars", common.get("input_max_chars", 4000)))
    output_max = int(config.get("max_output_chars", common.get("max_output_chars", 4000)))

    t0 = time.perf_counter()
    logger.info(
        "LG workflow start len(input)=%s overrides=%s",
        len(user_input),
        {k: v for k, v in config.items() if k in {"timeout_s", "max_steps"}},
    )

    if len(user_input) > input_max:
        msg = f"Input too long: {len(user_input)}>{input_max} characters"
        if safe_mode:
            logger.info("LG workflow blocked: %s", msg)
            return {"error": msg}

    async def _run_graph() -> str:
        try:
            # Try LangGraph minimal execution
            from langgraph.graph import StateGraph  # type: ignore

            def node_fn(state: Dict[str, Any]) -> Dict[str, Any]:
                # A tiny state update simulating a step
                state.setdefault("steps", 0)
                state["steps"] += 1
                state["message"] = f"processed: {user_input}"
                return state

            g = StateGraph(dict)
            for i in range(max_steps):
                name = f"n{i+1}"
                g.add_node(name, node_fn)
                if i > 0:
                    g.add_edge(f"n{i}", name)
            g.set_entry_point("n1")
            compiled = g.compile()
            result = compiled.invoke({})
            return str(result.get("message", "done"))
        except Exception as e:
            # Fallback mock
            logger.info("LG mock path due to error: %s", e)
            return f"[mock-langraph] echo: {user_input} ({e})"

    try:
        content = await asyncio.wait_for(_run_graph(), timeout=timeout_s)
    except asyncio.TimeoutError:
        duration_ms = int((time.perf_counter() - t0) * 1000)
        logger.info("LG workflow timeout after %ss duration_ms=%s", timeout_s, duration_ms)
        return {"error": f"Timed out after {timeout_s}s"}

    content = _truncate(content, output_max)
    duration_ms = int((time.perf_counter() - t0) * 1000)
    logger.info("LG workflow done out_len=%s steps=%s duration_ms=%s", len(content), max_steps, duration_ms)
    return {"output": content, "steps": max_steps}
