"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

JWT authentication using RS256.
- Private key signs tokens  (never leaves the server)
- Public key verifies tokens (safe to distribute)
- All secrets come from environment / key files — never hardcoded.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from jose.exceptions import ExpiredSignatureError

from config.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def create_token(
    user_id: str,
    role: str = "user",
    extra_claims: Optional[dict] = None,
) -> str:
    now = datetime.now(tz=timezone.utc)
    payload: dict = {
        "sub":  user_id,
        "role": role,
        "iss":  settings.JWT_ISSUER,
        "aud":  settings.JWT_AUDIENCE,
        "iat":  now,
        "exp":  now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    if extra_claims:
        payload.update(extra_claims)
    token = jwt.encode(payload, settings.jwt_private_key, algorithm=settings.JWT_ALGORITHM)
    logger.debug("JWT issued for user=%s role=%s", user_id, role)
    return token


def verify_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_public_key,
            algorithms=[settings.JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
        )
        return payload
    except ExpiredSignatureError:
        logger.warning("JWT expired")
        raise
    except JWTError as exc:
        logger.warning("JWT validation failed: %s", exc)
        raise


def extract_role(token: str) -> str:
    return verify_token(token).get("role", "user")
