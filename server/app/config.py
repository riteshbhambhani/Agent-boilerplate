import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml  # type: ignore


def _as_bool(val: Any, default: bool = False) -> bool:
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in {"1", "true", "yes", "y", "on"}


def _split_csv(val: Optional[str]) -> List[str]:
    if not val:
        return []
    return [x.strip() for x in val.split(",") if x.strip()]


def load_settings() -> Dict[str, Any]:
    """
    Load settings from config/settings.yaml if present, then allow environment
    variables to override.
    """
    base_dir = Path(__file__).resolve().parents[1]
    cfg_path = base_dir / "config" / "settings.yaml"
    data: Dict[str, Any] = {}
    if cfg_path.exists():
        with open(cfg_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

    # Server
    data.setdefault("server", {})
    data["server"].setdefault("host", os.getenv("HOST", data["server"].get("host", "0.0.0.0")))
    data["server"].setdefault("port", int(os.getenv("PORT", data["server"].get("port", 8000))))

    # Streaming
    data.setdefault("streaming", {})
    data["streaming"]["enabled"] = _as_bool(os.getenv("STREAMING_ENABLED", data["streaming"].get("enabled", True)), True)
    data["streaming"]["chunk_delay_ms"] = int(os.getenv("STREAM_CHUNK_DELAY_MS", data["streaming"].get("chunk_delay_ms", 100)))

    # Logging
    data.setdefault("logging", {})
    data["logging"].setdefault("level", os.getenv("LOG_LEVEL", data["logging"].get("level", "INFO")))
    data["logging"].setdefault("dir", os.getenv("LOG_DIR", data["logging"].get("dir", "logs")))
    data["logging"].setdefault("file", os.getenv("LOG_FILE", data["logging"].get("file", "app.log")))

    # Agent guardrails
    data.setdefault("agents", {})
    # LangChain defaults
    data["agents"].setdefault("langchain", {})
    lc = data["agents"]["langchain"]
    lc.setdefault("model", os.getenv("LC_MODEL", lc.get("model", "gpt-4o-mini")))
    lc.setdefault("temperature", float(os.getenv("LC_TEMPERATURE", lc.get("temperature", 0))))
    lc.setdefault("allowed_models", _split_csv(os.getenv("ALLOWED_LC_MODELS", ",".join(lc.get("allowed_models", [])))))

    # Common guardrails
    data["agents"].setdefault("common", {})
    cmn = data["agents"]["common"]
    cmn.setdefault("safe_mode", _as_bool(os.getenv("AGENT_SAFE_MODE", cmn.get("safe_mode", True)), True))
    cmn.setdefault("input_max_chars", int(os.getenv("AGENT_INPUT_MAX_CHARS", cmn.get("input_max_chars", 4000))))
    cmn.setdefault("max_output_chars", int(os.getenv("AGENT_MAX_OUTPUT_CHARS", cmn.get("max_output_chars", 4000))))
    cmn.setdefault("timeout_s", int(os.getenv("AGENT_TIMEOUT_S", cmn.get("timeout_s", 30))))
    cmn.setdefault("blocked_patterns", _split_csv(os.getenv("AGENT_BLOCKED_PATTERNS", ",".join(cmn.get("blocked_patterns", [])))))

    # LangGraph
    data["agents"].setdefault("langraph", {})
    lg = data["agents"]["langraph"]
    lg.setdefault("max_steps", int(os.getenv("LANGRAPH_MAX_STEPS", lg.get("max_steps", 3))))

    return data
