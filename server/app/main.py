import os
import logging
import logging.config
from pathlib import Path
import sys

import yaml  # type: ignore
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

# Ensure 'app' is importable when running as 'server.app.main'
# Insert the 'server' directory onto sys.path so 'app' becomes top-level
_server_dir = Path(__file__).resolve().parents[1]
if str(_server_dir) not in sys.path:
    sys.path.insert(0, str(_server_dir))

from app.routers import health, stream, agents, mcp  # noqa: E402
from app.routers import auth  # noqa: E402


def configure_logging() -> None:
    """Load logging configuration from config/logging.yaml and ensure log dir exists."""
    app_dir = Path(__file__).resolve().parents[1]
    project_root = app_dir.parent  # points to .../server
    config_path = app_dir / "config" / "logging.yaml"
    if config_path.exists():
        with open(config_path, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        # Ensure log directory exists if filename is specified in handlers
        try:
            handlers = cfg.get("handlers", {})
            resolved_paths = []
            for h in handlers.values():
                filename = h.get("filename")
                if filename:
                    # Make filename absolute relative to project root so running from any CWD works
                    log_path = Path(filename)
                    if not log_path.is_absolute():
                        # project_root points to repo root; e.g., <repo>/
                        log_path = project_root / log_path
                    log_path.parent.mkdir(parents=True, exist_ok=True)
                    h["filename"] = str(log_path)
                    resolved_paths.append(str(log_path))
        except Exception:
            pass
        logging.config.dictConfig(cfg)
        # Emit a confirmation that logging is configured and where files are written
        try:
            _lg = logging.getLogger(__name__)
            if resolved_paths:
                _lg.info("Logging configured. File handlers: %s", resolved_paths)
            else:
                _lg.info("Logging configured via %s", str(config_path))
        except Exception:
            pass
    else:
        logging.basicConfig(level=logging.INFO)


configure_logging()
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Backend Template", version="0.1.0")
logger.info("FastAPI app instantiated: title=%s version=%s", "AI Backend Template", "0.1.0")

# Request/response access logging with timing and request id
@app.middleware("http")
async def access_log_middleware(request: Request, call_next):
    rid = request.headers.get("x-request-id") or request.query_params.get("request_id")
    path = request.url.path
    method = request.method
    client = request.client.host if request.client else "-"
    import time
    t0 = time.perf_counter()
    logger.info("HTTP start %s %s rid=%s client=%s", method, path, rid, client)
    response = await call_next(request)
    dur_ms = int((time.perf_counter() - t0) * 1000)
    logger.info("HTTP done %s %s status=%s dur_ms=%s rid=%s", method, path, response.status_code, dur_ms, rid)
    return response

# Include routers for modular endpoints
app.include_router(health.router)
logger.info("Router mounted: /health")
app.include_router(stream.router)
logger.info("Router mounted: /stream")
app.include_router(agents.router)
logger.info("Router mounted: /agents (protected)")
app.include_router(mcp.router)
logger.info("Router mounted: /mcp")
app.include_router(auth.router)
logger.info("Router mounted: /auth")


@app.get("/")
async def root() -> dict:
    return {"message": "AI Backend Template is running"}

# CORS for frontend dev server
frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
logger.info("CORS configured: allow_origins=%s", [frontend_origin])
