"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

SQLAlchemy ORM models. Passwords are bcrypt-hashed — never stored plaintext.
Supports both SQLite (local/dev) and PostgreSQL (production) via DATABASE_URL.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean, Column, DateTime, ForeignKey,
    Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, relationship


def _now() -> datetime:
    return datetime.now(tz=timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id         = Column(String(36), primary_key=True, default=_uuid)
    email      = Column(String(255), unique=True, nullable=False, index=True)
    # bcrypt hash — NEVER plaintext
    password   = Column(String(255), nullable=False)
    role       = Column(String(32),  nullable=False, default="user")
    is_active  = Column(Boolean,     nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    api_keys   = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User id={self.id!r} email={self.email!r} role={self.role!r}>"


class APIKey(Base):
    __tablename__ = "api_keys"
    __table_args__ = (UniqueConstraint("key", name="uq_api_keys_key"),)

    id         = Column(String(36),  primary_key=True, default=_uuid)
    key        = Column(String(128), nullable=False, index=True)
    label      = Column(String(255), nullable=True)
    user_id    = Column(String(36),  ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    active     = Column(Boolean,     nullable=False, default=True)
    usage      = Column(Integer,     nullable=False, default=0)
    last_used  = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=_now, nullable=False)

    user       = relationship("User", back_populates="api_keys")

    def __repr__(self) -> str:
        return f"<APIKey id={self.id!r} user_id={self.user_id!r} active={self.active}>"


class GenerationJob(Base):
    """Tracks async generation jobs submitted through the worker queue."""
    __tablename__ = "generation_jobs"

    id          = Column(String(36),  primary_key=True, default=_uuid)
    user_id     = Column(String(36),  ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status      = Column(String(32),  nullable=False, default="pending")  # pending|done|failed|dead
    profile     = Column(String(32),  nullable=False, default="balanced")
    length      = Column(Integer,     nullable=False, default=5)
    result      = Column(Text,        nullable=True)
    error       = Column(Text,        nullable=True)
    retries     = Column(Integer,     nullable=False, default=0)
    created_at  = Column(DateTime(timezone=True), default=_now, nullable=False)
    updated_at  = Column(DateTime(timezone=True), default=_now, onupdate=_now, nullable=False)

    def __repr__(self) -> str:
        return f"<GenerationJob id={self.id!r} status={self.status!r}>"
