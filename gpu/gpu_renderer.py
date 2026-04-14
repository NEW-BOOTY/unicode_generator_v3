# Copyright © 2026 Devin B. Royal. All Rights Reserved.
#
# GPU-based rendering simulation.
# Uses CuPy (CUDA) when available; falls back to NumPy CPU simulation.
# The GPU kernel simulates parallel per-character distortion scoring,
# which can drive entropy weighting decisions in the generator.

from __future__ import annotations
import numpy as np
import logging

logger = logging.getLogger(__name__)

# ── Try to import CuPy (CUDA) ──────────────────────────────────────────────
try:
    import cupy as cp          # type: ignore
    _GPU_BACKEND = "cupy"
    logger.info("GPU backend: CuPy (CUDA)")
except ImportError:
    cp = None
    _GPU_BACKEND = "numpy"
    logger.info("GPU backend: NumPy (CPU simulation)")


def _xp():
    """Return cupy if available, else numpy."""
    return cp if cp is not None else np


def compute_entropy_weights(codepoints: list[int], profile_entropy: float) -> list[float]:
    """
    Given a list of Unicode codepoints and a scalar entropy level,
    return per-codepoint distortion weights computed in parallel on GPU/CPU.

    Algorithm (simulated GPU kernel):
        weight_i = sin(cp * entropy * pi) ^ 2 + noise_i
    Where noise_i is a small random perturbation seeded by codepoint value.
    """
    xp = _xp()

    cp_arr   = xp.array(codepoints, dtype=xp.float32)
    noise    = xp.abs(xp.sin(cp_arr * 0.0137))          # deterministic pseudo-noise
    base     = xp.sin(cp_arr * profile_entropy * xp.pi) ** 2
    weights  = base + noise * 0.1

    # Normalise to [0, 1]
    w_min, w_max = float(weights.min()), float(weights.max())
    if w_max > w_min:
        weights = (weights - w_min) / (w_max - w_min)
    else:
        weights = xp.ones_like(weights)

    return weights.tolist()


def gpu_batch_distort_scores(chars: list[str], max_marks: int, entropy: float) -> list[int]:
    """
    Simulate a GPU kernel that computes per-character mark counts in parallel.
    Returns a list of integer mark counts, one per input character.
    """
    codepoints = [ord(c[0]) for c in chars]
    weights    = compute_entropy_weights(codepoints, entropy)

    xp   = _xp()
    w    = xp.array(weights, dtype=xp.float32)
    raw  = xp.round(w * max_marks).astype(xp.int32)
    raw  = xp.clip(raw, 1, max_marks)

    return [int(v) for v in raw.tolist()]


def backend_info() -> dict:
    """Return information about the active GPU backend."""
    info = {"backend": _GPU_BACKEND}
    if cp is not None:
        try:
            dev        = cp.cuda.Device()
            info["device_id"]   = dev.id
            info["device_name"] = cp.cuda.runtime.getDeviceProperties(dev.id)["name"].decode()
            info["total_mem"]   = cp.cuda.runtime.getDeviceProperties(dev.id)["totalGlobalMem"]
        except Exception as exc:
            info["device_error"] = str(exc)
    return info
