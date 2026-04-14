"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

API key lifecycle management.
Keys are generated with secrets.token_urlsafe (cryptographically random).
"""
from __future__ import annotations

import logging
import secrets
from datetime import datetime, timezone

from db.session import get_db
from db.models  import APIKey, User
from config.settings import get_settings

logger   = logging.getLogger(__name__)
settings = get_settings()


def create_api_key(user_id: str, label: str = "") -> str:
    """
    Generate a new API key for user_id, persist it, and return the raw key.
    The raw key is returned ONCE — it is not recoverable after this call.
    """
    raw_key = secrets.token_urlsafe(settings.API_KEY_LENGTH)
    with get_db() as db:
        record = APIKey(key=raw_key, user_id=user_id, label=label)
        db.add(record)
    logger.info("API key created for user_id=%s label=%r", user_id, label)
    return raw_key


def validate_api_key(key: str) -> bool:
    """
    Return True and update usage stats if the key is active; False otherwise.
    Uses a constant-time comparison to resist timing attacks.
    """
    with get_db() as db:
        records = db.query(APIKey).filter_by(active=True).all()
        for record in records:
            if secrets.compare_digest(record.key, key):
                record.usage     += 1
                record.last_used  = datetime.now(tz=timezone.utc)
                return True
    return False


def revoke_api_key(key_id: str, requesting_user_id: str, is_admin: bool = False) -> bool:
    """Deactivate an API key by its UUID. Owners and admins may revoke."""
    with get_db() as db:
        record = db.query(APIKey).filter_by(id=key_id).first()
        if not record:
            return False
        if not is_admin and record.user_id != requesting_user_id:
            logger.warning(
                "Revoke denied: user %s tried to revoke key owned by %s",
                requesting_user_id, record.user_id,
            )
            return False
        record.active = False
        logger.info("API key %s revoked by %s", key_id, requesting_user_id)
        return True


def list_user_keys(user_id: str) -> list[APIKey]:
    """Return all API key records for a user (active and inactive)."""
    with get_db() as db:
        return db.query(APIKey).filter_by(user_id=user_id).all()
