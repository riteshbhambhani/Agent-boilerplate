from typing import List, Optional, Dict, Any, AsyncGenerator

import logging
from fastapi import APIRouter, Body, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from app.agents.langchain_agent import run_langchain_agent
from app.agents.langraph_agent import run_langraph_workflow
from app.agents.summarize_agent import run_summarize_agent
from app.agents.mini_workflow import run_mini_workflow
from app.routers.auth import require_auth

router = APIRouter(prefix="/agents", tags=["agents"], dependencies=[Depends(require_auth)]) 
logger = logging.getLogger(__name__)


class CommonOverrides(BaseModel):
    safe_mode: Optional[bool] = Field(default=None, description="If true, hard-blocks on violations")
    timeout_s: Optional[int] = Field(default=None, ge=1, le=300)
    input_max_chars: Optional[int] = Field(default=None, ge=1, le=100000)
    max_output_chars: Optional[int] = Field(default=None, ge=1, le=100000)
    blocked_patterns: Optional[List[str]] = None


class LangChainOverrides(CommonOverrides):
    model: Optional[str] = None
    temperature: Optional[float] = Field(default=None, ge=0, le=2)
    allowed_models: Optional[List[str]] = None


class LangGraphOverrides(CommonOverrides):
    max_steps: Optional[int] = Field(default=None, ge=1, le=50)


class AgentRequest(BaseModel):
    input: str
    config: Dict[str, Any] | None = None


@router.post("/langchain/run")
async def run_langchain(
    request: Request,
    req: AgentRequest,
    overrides: LangChainOverrides | None = Body(default=None),
):
    rid = request.headers.get("x-request-id") or request.query_params.get("request_id")
    logger.info("POST /agents/langchain/run start len(input)=%s rid=%s", len(req.input), rid)
    cfg: Dict[str, Any] = dict(req.config or {})
    if overrides:
        cfg.update({k: v for k, v in overrides.dict(exclude_none=True).items()})
    result = await run_langchain_agent(req.input, cfg)
    logger.info("POST /agents/langchain/run done has_error=%s rid=%s", bool(result and result.get("error")), rid)
    return {"result": result}


@router.post("/langraph/run")
async def run_langraph(
    request: Request,
    req: AgentRequest,
    overrides: LangGraphOverrides | None = Body(default=None),
):
    rid = request.headers.get("x-request-id") or request.query_params.get("request_id")
    logger.info("POST /agents/langraph/run start len(input)=%s rid=%s", len(req.input), rid)
    cfg: Dict[str, Any] = dict(req.config or {})
    if overrides:
        cfg.update({k: v for k, v in overrides.dict(exclude_none=True).items()})
    result = await run_langraph_workflow(req.input, cfg)
    logger.info("POST /agents/langraph/run done has_error=%s rid=%s", bool(result and result.get("error")), rid)
    return {"result": result}


@router.post("/summarize/run")
async def run_summarize(
    request: Request,
    req: AgentRequest,
    overrides: LangChainOverrides | None = Body(default=None),
):
    rid = request.headers.get("x-request-id") or request.query_params.get("request_id")
    logger.info("POST /agents/summarize/run start len(input)=%s rid=%s", len(req.input), rid)
    cfg: Dict[str, Any] = dict(req.config or {})
    if overrides:
        cfg.update({k: v for k, v in overrides.dict(exclude_none=True).items()})
    result = await run_summarize_agent(req.input, cfg)
    logger.info("POST /agents/summarize/run done has_error=%s rid=%s", bool(result and result.get("error")), rid)
    return {"result": result}


@router.post("/mini/run")
async def run_mini(
    request: Request,
    req: AgentRequest,
    overrides: LangGraphOverrides | None = Body(default=None),
):
    rid = request.headers.get("x-request-id") or request.query_params.get("request_id")
    logger.info("POST /agents/mini/run start len(input)=%s rid=%s", len(req.input), rid)
    cfg: Dict[str, Any] = dict(req.config or {})
    if overrides:
        cfg.update({k: v for k, v in overrides.dict(exclude_none=True).items()})
    result = await run_mini_workflow(req.input, cfg)
    logger.info("POST /agents/mini/run done has_error=%s rid=%s", bool(result and result.get("error")), rid)
    return {"result": result}


@router.get("/langchain/stream")
async def stream_langchain(input: str, request: Request, request_id: Optional[str] = None) -> StreamingResponse:
    async def gen() -> AsyncGenerator[bytes, None]:
        """Stream tokens/content over SSE. Falls back to mocked chunks if provider not configured."""
        try:
            rid_local = request.headers.get("x-request-id") or request_id or request.query_params.get("request_id")
            logger.info("GET /agents/langchain/stream start len(input)=%s rid=%s", len(input), rid_local)
            # Try to stream via LangChain if available
            from langchain_core.prompts import PromptTemplate  # type: ignore
            from langchain_openai import ChatOpenAI  # type: ignore

            prompt = PromptTemplate.from_template(
                "You are a helpful assistant. Stream your answer as you generate it. Question: {q}"
            )
            llm = ChatOpenAI(streaming=True)  # relies on OPENAI_API_KEY

            async def on_token(token: str) -> None:
                yield_bytes = f"data: {token}\n\n".encode()
                # noqa: we yield via async generator by placing into local closure
                nonlocal queue
                queue.append(yield_bytes)

            # Use a simple queue pattern for callback -> generator handoff
            queue: list[bytes] = []

            # Build runnable and start a background task
            chain = prompt | llm
            # astream events API varies; use a simple astream on content chunks
            async for chunk in chain.astream({"q": input}):
                content = getattr(chunk, "content", None)
                if isinstance(content, str) and content:
                    yield f"data: {content}\n\n".encode()
            yield b"data: [DONE]\n\n"
            logger.info("GET /agents/langchain/stream complete (LLM) rid=%s", rid_local)
            return
        except Exception:
            # Fallback mock: stream a few chunks
            parts = ["Thinking... ", "Formulating answer... ", "Here is a brief response."]
            for p in parts:
                yield f"data: {p}\n\n".encode()
            yield b"data: [DONE]\n\n"
            rid_local = request.headers.get("x-request-id") or request_id or request.query_params.get("request_id")
            logger.info("GET /agents/langchain/stream complete (mock) rid=%s", rid_local)

    return StreamingResponse(gen(), media_type="text/event-stream")
