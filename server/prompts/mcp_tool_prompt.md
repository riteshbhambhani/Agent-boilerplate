# Prompt: Create a New MCP Tool

Context:
- Tools live in `app/tools/`, exported via `app/tools/__init__.py` map `TOOLS`.
- FastAPI router: `app/routers/mcp.py` calls tool via `await TOOLS[name](payload)`.

Task:
- Implement `app/tools/<tool_file>.py` with:

```python
from typing import Any, Dict

async def run(payload: Dict[str, Any]) -> Dict[str, Any]:
    # Implement business logic here
    return {"tool": "<tool_name>", "result": ...}
```

- Add it to `app/tools/__init__.py` TOOLS registry.
- Keep functions side-effect free and validate input payloads.
- Include short docstring and type hints.

Replace:
- <tool_file>
- <tool_name>
- <payload_contract>
