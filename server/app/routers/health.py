import asyncio
import logging
from fastapi import APIRouter

from app.agents.langchain_agent import run_langchain_agent
from app.agents.langraph_agent import run_langraph_workflow
from app.tools import TOOLS

router = APIRouter(tags=["health"]) 
logger = logging.getLogger(__name__)


@router.get("/health")
async def health() -> dict:
    logger.info("/health probe start")
    checks = {
        "langchain": False,
        "langraph": False,
        "mcp": False,
    }
    details: dict = {}

    # LangChain quick self-check (runs with mock fallback if provider not configured)
    try:
        lc_res = await asyncio.wait_for(
            run_langchain_agent("ping", {"timeout_s": 5, "max_output_chars": 64}),
            timeout=6,
        )
        checks["langchain"] = True
        details["langchain"] = {"ok": True, "sample": lc_res.get("output", "")}
    except Exception as e:
        details["langchain"] = {"ok": False, "error": str(e)}

    # LangGraph quick self-check
    try:
        lg_res = await asyncio.wait_for(
            run_langraph_workflow("ping", {"timeout_s": 5, "max_output_chars": 64, "max_steps": 1}),
            timeout=6,
        )
        checks["langraph"] = True
        details["langraph"] = {"ok": True, "sample": lg_res.get("output", "")}
    except Exception as e:
        details["langraph"] = {"ok": False, "error": str(e)}

    # MCP tools registry and trivial invocation
    try:
        has_tools = all(name in TOOLS for name in ("tool_a", "tool_b"))
        if has_tools:
            # Run minimal invocations
            a_res = await asyncio.wait_for(TOOLS["tool_a"]({"text": "x"}), timeout=3)
            b_res = await asyncio.wait_for(TOOLS["tool_b"]({"a": 1, "b": 2}), timeout=3)
            checks["mcp"] = True
            details["mcp"] = {"ok": True, "tool_a": a_res, "tool_b": b_res}
        else:
            details["mcp"] = {"ok": False, "error": "Missing tools in registry"}
    except Exception as e:
        details["mcp"] = {"ok": False, "error": str(e)}

    overall_ok = all(checks.values())
    status = "ok" if overall_ok else "degraded"
    logger.info("/health result status=%s checks=%s", status, checks)
    return {"status": status, "checks": checks, "details": details}
