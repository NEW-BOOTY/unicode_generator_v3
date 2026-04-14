"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

Settings — all configuration loaded from environment variables.
Never hardcode secrets. Use a .env file locally (loaded by python-dotenv).
"""
from __future__ import annotations
import os
from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the project root if it exists (dev convenience)
_ENV_FILE = Path(__file__).resolve().parents[1] / ".env"
load_dotenv(_ENV_FILE)


class Settings:
    # ── JWT (RS256) ──────────────────────────────────────────────────────
    # Point these at PEM files.  Generate with:
    #   openssl genrsa -out private.pem 4096
    #   openssl rsa -in private.pem -pubout -out public.pem
    JWT_PRIVATE_KEY_PATH: str  = os.environ.get("JWT_PRIVATE_KEY_PATH", "keys/private.pem")
    JWT_PUBLIC_KEY_PATH: str   = os.environ.get("JWT_PUBLIC_KEY_PATH",  "keys/public.pem")
    JWT_ALGORITHM: str         = "RS256"
    JWT_EXPIRE_MINUTES: int    = int(os.environ.get("JWT_EXPIRE_MINUTES", "60"))
    JWT_ISSUER: str            = os.environ.get("JWT_ISSUER", "unicode-saas")
    JWT_AUDIENCE: str          = os.environ.get("JWT_AUDIENCE", "unicode-saas-api")

    # ── Database ─────────────────────────────────────────────────────────
    # SQLite for local/dev; swap for postgresql:// in production.
    DATABASE_URL: str          = os.environ.get(
        "DATABASE_URL", "sqlite:///./unicode_saas.db"
    )

    # ── Redis ────────────────────────────────────────────────────────────
    REDIS_URL: str             = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    REDIS_REQUIRED: bool       = os.environ.get("REDIS_REQUIRED", "false").lower() == "true"

    # ── Rate limiting ────────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "100"))

    # ── API service ──────────────────────────────────────────────────────
    API_HOST: str              = os.environ.get("API_HOST", "0.0.0.0")
    API_PORT: int              = int(os.environ.get("API_PORT", "8000"))
    GATEWAY_PORT: int          = int(os.environ.get("GATEWAY_PORT", "9000"))

    # ── Security ─────────────────────────────────────────────────────────
    BCRYPT_ROUNDS: int         = int(os.environ.get("BCRYPT_ROUNDS", "12"))
    API_KEY_LENGTH: int        = int(os.environ.get("API_KEY_LENGTH", "48"))

    # ── Worker ───────────────────────────────────────────────────────────
    WORKER_MAX_RETRIES: int    = int(os.environ.get("WORKER_MAX_RETRIES", "3"))
    WORKER_RETRY_DELAY: float  = float(os.environ.get("WORKER_RETRY_DELAY", "1.0"))
    DEAD_LETTER_QUEUE: str     = os.environ.get("DEAD_LETTER_QUEUE", "jobs:dead")

    # ── Observability ────────────────────────────────────────────────────
    LOG_LEVEL: str             = os.environ.get("LOG_LEVEL", "INFO")
    ENABLE_METRICS: bool       = os.environ.get("ENABLE_METRICS", "true").lower() == "true"

    def _read_key(self, path: str) -> str:
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(
                f"Key file not found: {path}. "
                "Run: bash manage.sh --generate-keys"
            )
        return p.read_text()

    @property
    def jwt_private_key(self) -> str:
        return self._read_key(self.JWT_PRIVATE_KEY_PATH)

    @property
    def jwt_public_key(self) -> str:
        return self._read_key(self.JWT_PUBLIC_KEY_PATH)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
