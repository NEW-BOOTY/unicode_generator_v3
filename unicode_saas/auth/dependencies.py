"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

FastAPI dependency injectors for authentication and authorization.
"""
from __future__ import annotations
import logging
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from jose import JWTError

from auth.jwt import verify_token
from auth.apikey import validate_api_key

logger = logging.getLogger(__name__)


async def require_jwt(authorization: Optional[str] = Header(None)) -> dict:
    """Require a valid Bearer JWT. Returns the decoded payload."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization[7:]
    try:
        return verify_token(token)
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid or expired token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def require_admin(payload: dict = Depends(require_jwt)) -> dict:
    """Require the JWT role claim to be 'admin'."""
    if payload.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return payload


async def require_api_key(x_api_key: Optional[str] = Header(None)) -> str:
    """Require a valid X-API-Key header. Returns the key on success."""
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-API-Key header is required",
        )
    if not validate_api_key(x_api_key):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key",
        )
    return x_api_key


async def require_jwt_or_api_key(
    authorization: Optional[str] = Header(None),
    x_api_key: Optional[str] = Header(None),
) -> dict:
    """Accept either a valid Bearer JWT or a valid X-API-Key."""
    if x_api_key:
        if validate_api_key(x_api_key):
            return {"sub": "api_key_user", "role": "user", "via": "api_key"}
        raise HTTPException(status_code=401, detail="Invalid API key")
    if authorization and authorization.startswith("Bearer "):
        try:
            return verify_token(authorization[7:])
        except JWTError as exc:
            raise HTTPException(status_code=401, detail=str(exc))
    raise HTTPException(status_code=401, detail="Authentication required (Bearer token or X-API-Key)")
