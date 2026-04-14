# Copyright © 2026 Devin B. Royal. All Rights Reserved.

from __future__ import annotations
import sys
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from generator.unicode_pools import BASE_GLYPHS
from generator.entropy_engine import EntropyEngine
from generator.renderer import Renderer
from generator.safety import SafetyFilter
from generator.config import PROFILE_CONFIG, RenderProfile


class UnicodeGenerator:

    def __init__(self, profile: str = "balanced", seed=None, use_gpu: bool = True):
        self.profile  = RenderProfile(profile)
        self.config   = dict(PROFILE_CONFIG[self.profile])
        self.engine   = EntropyEngine(seed)
        self.renderer = Renderer(self.engine, self.config)
        self._use_gpu = use_gpu

    def _precompute_gpu_scores(self, chars: list) -> list:
        if not self._use_gpu:
            return []
        try:
            from gpu.gpu_renderer import gpu_batch_distort_scores
            return gpu_batch_distort_scores(
                chars,
                self.config["max_marks"],
                self.config["entropy"],
            )
        except Exception:
            return []

    def generate(self, length: int = 5) -> str:
        base_chars = [self.engine.choice(BASE_GLYPHS) for _ in range(length)]
        gpu_counts = self._precompute_gpu_scores(base_chars)
        output = []
        for i, base in enumerate(base_chars):
            if gpu_counts and i < len(gpu_counts):
                orig = self.config["max_marks"]
                self.config["max_marks"] = max(1, gpu_counts[i])
                distorted = self.renderer.apply_distortion(base)
                self.config["max_marks"] = orig
            else:
                distorted = self.renderer.apply_distortion(base)
            output.append(distorted)
        result = "".join(output)
        result = SafetyFilter.strip_dangerous(result)
        SafetyFilter.validate_length(result)
        return result

    def generate_batch(self, count: int = 10, length: int = 5) -> list:
        return [self.generate(length=length) for _ in range(count)]
