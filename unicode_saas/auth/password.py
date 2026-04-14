"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

Bcrypt password hashing. Passwords are NEVER stored in plaintext.
"""
from passlib.context import CryptContext
from config.settings import get_settings

settings = get_settings()

_ctx = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=settings.BCRYPT_ROUNDS,
)


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of the plaintext password."""
    return _ctx.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Return True if plain matches the stored bcrypt hash."""
    return _ctx.verify(plain, hashed)
