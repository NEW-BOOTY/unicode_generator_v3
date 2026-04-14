# Copyright © 2026 Devin B. Royal. All Rights Reserved.

from __future__ import annotations
import json
import logging
import os
import sys
from typing import Optional

# ── Ensure project root is on path ────────────────────────────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """
You are an expert Unicode obfuscation engineer.
Given a sample of distorted Unicode text and a desired obfuscation goal,
analyse the current distortion level and return a JSON object with these fields:

{
  "analysis": "<brief analysis of current distortion>",
  "recommended_profile": "<safe|balanced|aggressive|chaotic>",
  "recommended_max_marks": <integer 1-100>,
  "recommended_entropy": <float 0.0-1.0>,
  "allow_zero_width": <true|false>,
  "reasoning": "<why these values achieve the goal>"
}

Return ONLY valid JSON. No markdown fences, no preamble.
"""


def ai_recommend_config(
    sample_output: str,
    goal:          str = "maximize visual confusion while remaining renderable",
    api_key:       Optional[str] = None,
    model:         str = "claude-sonnet-4-20250514",
) -> dict:
    key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
    if not key:
        raise EnvironmentError(
            "ANTHROPIC_API_KEY is not set. Export it or pass api_key= explicitly."
        )
    try:
        import anthropic
    except ImportError:
        raise ImportError("Run: pip install anthropic")

    client = anthropic.Anthropic(api_key=key)
    user_message = (
        f"Goal: {goal}\n\n"
        f"Sample output (repr): {repr(sample_output)}\n\n"
        "Provide your JSON recommendation."
    )
    response = client.messages.create(
        model=model,
        max_tokens=512,
        system=_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )
    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        logger.error("Failed to parse AI response: %s\nRaw: %s", exc, raw)
        raise


class AIEntropyShaper:

    def __init__(self, generator, api_key: Optional[str] = None):
        from generator.config import PROFILE_CONFIG, RenderProfile
        self.generator = generator
        self.api_key   = api_key
        self._pc       = PROFILE_CONFIG
        self._rp       = RenderProfile

    def shape(self, goal: str = "maximize visual confusion") -> dict:
        sample = self.generator.generate(length=10)
        rec    = ai_recommend_config(sample, goal=goal, api_key=self.api_key)
        try:
            profile = self._rp(rec.get("recommended_profile", "balanced"))
            self.generator.config = dict(self._pc[profile])
        except ValueError:
            pass
        if "recommended_max_marks" in rec:
            self.generator.config["max_marks"] = int(rec["recommended_max_marks"])
        if "recommended_entropy" in rec:
            self.generator.config["entropy"] = float(rec["recommended_entropy"])
        if "allow_zero_width" in rec:
            self.generator.config["allow_zero_width"] = bool(rec["allow_zero_width"])
        from generator.renderer import Renderer
        self.generator.renderer = Renderer(self.generator.engine, self.generator.config)
        return rec
