from typing import Any, Dict

async def run(payload: Dict[str, Any]) -> Dict[str, Any]:
    # Example MCP tool: returns payload with a small transformation
    text = str(payload.get("text", ""))
    return {"tool": "tool_a", "length": len(text), "upper": text.upper()}
