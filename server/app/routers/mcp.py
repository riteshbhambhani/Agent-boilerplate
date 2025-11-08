from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.tools import TOOLS

router = APIRouter(prefix="/mcp/tools", tags=["mcp"]) 

class ToolRequest(BaseModel):
    payload: dict | None = None

@router.post("/{tool_name}")
async def invoke_tool(tool_name: str, req: ToolRequest):
    tool = TOOLS.get(tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail=f"Unknown tool: {tool_name}")
    result = await tool(req.payload or {})
    return {"tool": tool_name, "result": result}
