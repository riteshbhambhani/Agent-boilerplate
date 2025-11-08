# Prompt: Create/Extend a LangGraph Workflow (Bounded)

Context:
- Central settings: `app/config.py`
- Example workflow: `app/agents/langraph_agent.py`
- Guards: `safe_mode`, `input_max_chars`, `max_output_chars`, `timeout_s`, plus `max_steps`

Task:
- Implement `async def run_<name>_workflow(user_input: str, config: dict) -> dict` using LangGraph.
- Build a minimal `StateGraph` with named nodes and a bounded number of steps (`max_steps`).
- Use `asyncio.wait_for` to bound total execution time.
- Return `{ "output": <string>, "steps": <int> }` or `{ "error": <string> }` on guardrail violations/timeouts.

Replace:
- <WORKFLOW_NAME>
- <NODE_DESCRIPTIONS>

Considerations:
- Graph API may evolve; keep graph minimal and robust.
- Provide a mock fallback if LangGraph is unavailable.
