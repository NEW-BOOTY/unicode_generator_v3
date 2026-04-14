# Copyright © 2026 Devin B. Royal. All Rights Reserved.

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

# ── Generator ────────────────────────────────────────────────────────────
from generator.generator import UnicodeGenerator

@pytest.mark.parametrize("profile", ["safe", "balanced", "aggressive", "chaotic"])
def test_generate_profiles(profile):
    gen = UnicodeGenerator(profile=profile, seed=0, use_gpu=False)
    out = gen.generate(length=5)
    assert isinstance(out, str) and len(out) > 0

def test_generate_deterministic():
    a = UnicodeGenerator(profile="balanced", seed=42, use_gpu=False).generate(length=10)
    b = UnicodeGenerator(profile="balanced", seed=42, use_gpu=False).generate(length=10)
    assert a == b

def test_generate_batch():
    gen = UnicodeGenerator(profile="safe", seed=1, use_gpu=False)
    batch = gen.generate_batch(count=5, length=3)
    assert len(batch) == 5

# ── Safety ───────────────────────────────────────────────────────────────
from generator.safety import SafetyFilter

def test_strip_dangerous():
    dangerous = "hello\u202Eworld"
    cleaned   = SafetyFilter.strip_dangerous(dangerous)
    assert "\u202E" not in cleaned

def test_validate_length_ok():
    SafetyFilter.validate_length("a" * 100)

def test_validate_length_fail():
    with pytest.raises(ValueError):
        SafetyFilter.validate_length("a" * 5000)

# ── Analyzer ─────────────────────────────────────────────────────────────
from analyzer.attack_surface import analyze

def test_analyze_safe():
    report = analyze("hello")
    assert report.risk_level in ("NONE", "LOW")

def test_analyze_bidi():
    report = analyze("hello\u202Eworld")
    assert len(report.bidi_overrides) > 0
    assert report.risk_level in ("HIGH", "CRITICAL")

# ── GPU (NumPy fallback) ──────────────────────────────────────────────────
from gpu.gpu_renderer import gpu_batch_distort_scores, backend_info

def test_gpu_scores():
    scores = gpu_batch_distort_scores(["a", "b", "c"], max_marks=10, entropy=0.5)
    assert len(scores) == 3
    assert all(1 <= s <= 10 for s in scores)

def test_gpu_backend_info():
    info = backend_info()
    assert "backend" in info
