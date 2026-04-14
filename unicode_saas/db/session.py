"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

Database session factory. Supports SQLite (local) and PostgreSQL (production)
via the DATABASE_URL environment variable — no code changes required to switch.
"""
from __future__ import annotations

import logging
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from config.settings import get_settings
from db.models import Base

logger   = logging.getLogger(__name__)
settings = get_settings()

# SQLite-specific pragma for FK enforcement (ignored by Postgres)
_connect_args = {"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,   # detect stale connections
    echo=False,
)

# Enable WAL mode + FK enforcement for SQLite
if "sqlite" in settings.DATABASE_URL:
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _):
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    """Create all tables if they don't exist (dev convenience — use Alembic in prod)."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables initialised")


@contextmanager
def get_db() -> Generator[Session, None, None]:
    """Context-manager session with automatic commit/rollback."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_db_dep() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a session and ensures cleanup."""
    with get_db() as db:
        yield db
