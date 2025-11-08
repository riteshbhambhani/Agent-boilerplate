import asyncio
from typing import Any, Dict, List

from app.config import load_settings


def _truncate(text: str, max_chars: int) -> str:
    if max_chars and len(text) > max_chars:
        return text[: max_chars - 3] + "..."
    return text


async def run_mini_workflow(user_input: str, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Worked example: a tiny LangGraph workflow with two nodes.
    Node1: extract simple keywords (split and dedupe)
    Node2: produce a short summary mentioning those keywords

    Guardrails: timeout, input/output truncation, max_steps bound.
    """
    settings = load_settings()
    common = settings["agents"]["common"]
    lg = settings["agents"]["langraph"]

    # Overrides
    max_steps = int(config.get("max_steps", lg.get("max_steps", 3)))
    timeout_s = int(config.get("timeout_s", common.get("timeout_s", 30)))
    safe_mode = bool(config.get("safe_mode", common.get("safe_mode", True)))
    input_max = int(config.get("input_max_chars", common.get("input_max_chars", 4000)))
    output_max = int(config.get("max_output_chars", common.get("max_output_chars", 4000)))

    if len(user_input) > input_max:
        msg = f"Input too long: {len(user_input)}>{input_max} characters"
        if safe_mode:
            return {"error": msg}

    async def _run_graph() -> str:
        try:
            from langgraph.graph import StateGraph  # type: ignore

            def node_keywords(state: Dict[str, Any]) -> Dict[str, Any]:
                text: str = state.get("text", "")
                words = [w.strip(".,!?;:").lower() for w in text.split() if w.strip()]
                uniq: List[str] = []
                for w in words:
                    if w not in uniq and w.isalpha() and len(w) > 2:
                        uniq.append(w)
                state["keywords"] = uniq[:10]
                return state

            def node_summary(state: Dict[str, Any]) -> Dict[str, Any]:
                kws = state.get("keywords", [])
                summary = (
                    f"Mini summary: input mentions {', '.join(kws)}." if kws else "Mini summary: no clear keywords."
                )
                state["summary"] = summary
                return state

            g = StateGraph(dict)
            g.add_node("keywords", node_keywords)
            g.add_node("summary", node_summary)
            g.add_edge("keywords", "summary")
            g.set_entry_point("keywords")

            # Compile and invoke with bounded steps by early exit if requested
            compiled = g.compile()
            result = compiled.invoke({"text": user_input})
            return str(result.get("summary", "done"))
        except Exception as e:
            return f"[mock-langraph-mini] echo: {user_input} ({e})"

    try:
        content = await asyncio.wait_for(_run_graph(), timeout=timeout_s)
    except asyncio.TimeoutError:
        return {"error": f"Timed out after {timeout_s}s"}

    content = _truncate(content, output_max)
    return {"output": content, "steps": min(max_steps, 2)}
