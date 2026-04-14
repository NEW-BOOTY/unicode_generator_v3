"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

SaaS core generator — thin adapter over the shared engine.
Imports from the root unicode_generator package so there is zero duplication.
"""
from __future__ import annotations
import sys
import os

# ── Resolve project root so we can import the shared engine ───────────────
_SAAS_ROOT   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # .../unicode_saas
_ENGINE_ROOT = os.path.dirname(_SAAS_ROOT)                                   # .../unicode_generator
for _p in (_ENGINE_ROOT, _SAAS_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from generator.generator import UnicodeGenerator   # noqa: E402 — shared engine
from generator.config    import RenderProfile       # noqa: E402


def build_generator(
    profile:  str  = "balanced",
    seed:     int  | None = None,
    use_gpu:  bool = True,
) -> UnicodeGenerator:
    """Return a configured UnicodeGenerator instance."""
    return UnicodeGenerator(profile=profile, seed=seed, use_gpu=use_gpu)


def generate_one(profile: str = "balanced", length: int = 5, seed: int | None = None) -> str:
    return build_generator(profile=profile, seed=seed).generate(length=length)


def generate_batch(
    profile: str       = "balanced",
    length:  int       = 5,
    count:   int       = 1,
    seed:    int | None = None,
) -> list[str]:
    return build_generator(profile=profile, seed=seed).generate_batch(count=count, length=length)
