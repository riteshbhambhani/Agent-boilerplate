from typing import Any, Dict

async def run(payload: Dict[str, Any]) -> Dict[str, Any]:
    # Example MCP tool: simple arithmetic
    a = float(payload.get("a", 0))
    b = float(payload.get("b", 0))
    return {"tool": "tool_b", "sum": a + b, "product": a * b}
