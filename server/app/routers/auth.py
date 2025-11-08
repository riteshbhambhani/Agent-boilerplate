from __future__ import annotations

import time
import uuid
from typing import Dict, Optional, Tuple

import logging
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel

router = APIRouter(prefix="/auth", tags=["auth"]) 
logger = logging.getLogger(__name__)

# In-memory session store (mock). In production use a DB/Redis/JWTs.
# token -> (username, exp_epoch, refresh_exp_epoch)
_SESSIONS: Dict[str, Tuple[str, int, int]] = {}

HARDCODED_USER = "admin"
HARDCODED_PASS = "password123"

# Policy
ACCESS_TTL_S = 30 * 60        # 30 minutes
REFRESH_WINDOW_S = 24 * 60 * 60  # 24 hours


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    expires_in: int


class LogoutResponse(BaseModel):
    revoked: bool


class RefreshResponse(BaseModel):
    token: str
    expires_in: int


def _issue_token(username: str) -> Tuple[str, int]:
    now = int(time.time())
    exp = now + ACCESS_TTL_S
    refresh_exp = now + REFRESH_WINDOW_S
    token = uuid.uuid4().hex
    _SESSIONS[token] = (username, exp, refresh_exp)
    return token, exp


def _try_parse_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.split()
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1]
    return None


@router.post("/login", response_model=LoginResponse)
async def login(req: LoginRequest) -> LoginResponse:
    if req.username != HARDCODED_USER or req.password != HARDCODED_PASS:
        logger.info("/auth/login failed for user=%s", req.username)
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token, exp = _issue_token(req.username)
    logger.info("/auth/login success user=%s exp_in=%ss", req.username, exp - int(time.time()))
    return LoginResponse(token=token, expires_in=exp - int(time.time()))


@router.post("/logout", response_model=LogoutResponse)
async def logout(token: Optional[str] = None, authorization: Optional[str] = Header(default=None)) -> LogoutResponse:
    tok = token or _try_parse_bearer(authorization)
    if tok and tok in _SESSIONS:
        _SESSIONS.pop(tok, None)
        logger.info("/auth/logout revoked token prefix=%s", (tok[:6] if tok else ""))
        return LogoutResponse(revoked=True)
    logger.info("/auth/logout token not found or missing")
    return LogoutResponse(revoked=False)


@router.post("/refresh", response_model=RefreshResponse)
async def refresh(token: Optional[str] = None, authorization: Optional[str] = Header(default=None)) -> RefreshResponse:
    tok = token or _try_parse_bearer(authorization)
    if not tok or tok not in _SESSIONS:
        logger.info("/auth/refresh invalid token")
        raise HTTPException(status_code=401, detail="Invalid token")
    username, exp, refresh_exp = _SESSIONS[tok]
    now = int(time.time())
    if now > refresh_exp:
        _SESSIONS.pop(tok, None)
        logger.info("/auth/refresh window expired user=%s", username)
        raise HTTPException(status_code=401, detail="Refresh window expired")
    # rotate token
    _SESSIONS.pop(tok, None)
    new_token, new_exp = _issue_token(username)
    logger.info("/auth/refresh rotated token user=%s exp_in=%ss", username, new_exp - now)
    return RefreshResponse(token=new_token, expires_in=new_exp - now)


def validate_token(token: Optional[str]) -> bool:
    if not token:
        return False
    data = _SESSIONS.get(token)
    if not data:
        return False
    _, exp, _ = data
    return int(time.time()) <= exp


def require_auth(authorization: Optional[str] = Header(default=None), token: Optional[str] = None) -> None:
    tok = token or _try_parse_bearer(authorization)
    if not validate_token(tok):
        raise HTTPException(status_code=401, detail="Unauthorized")
