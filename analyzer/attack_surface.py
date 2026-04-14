# Copyright © 2026 Devin B. Royal. All Rights Reserved.

from __future__ import annotations
import sys
import os
import unicodedata
import re
from dataclasses import dataclass, field
from typing import Optional

# ── Ensure project root is on path ────────────────────────────────────────
_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

try:
    import regex as _re
except ImportError:
    _re = re

from generator.unicode_pools import BIDI_CONTROLS, ZERO_WIDTH, HOMOGLYPHS, INVISIBLE_FORMAT


@dataclass
class AttackSurfaceReport:
    text:                  str
    length:                int                = 0
    grapheme_count:        int                = 0
    bidi_overrides:        list               = field(default_factory=list)
    zero_width_chars:      list               = field(default_factory=list)
    invisible_format:      list               = field(default_factory=list)
    homoglyph_suspects:    list               = field(default_factory=list)
    combining_mark_counts: dict               = field(default_factory=dict)
    max_stack_depth:       int                = 0
    mixed_scripts:         list               = field(default_factory=list)
    normalization_diff:    bool               = False
    risk_score:            float              = 0.0
    risk_level:            str               = "NONE"


def _script_of(char: str) -> Optional[str]:
    try:
        name = unicodedata.name(char, "")
        if not name:
            return None
        return name.split()[0] if name.split() else None
    except Exception:
        return None


def analyze(text: str) -> AttackSurfaceReport:
    report        = AttackSurfaceReport(text=text)
    report.length = len(text)

    # Grapheme count
    if hasattr(_re, "findall"):
        graphemes = _re.findall(r"\X", text)
    else:
        graphemes = list(text)
    report.grapheme_count = len(graphemes)

    # Bidi overrides
    report.bidi_overrides = [hex(ord(c)) for c in text if c in BIDI_CONTROLS]

    # Zero-width chars
    report.zero_width_chars = [hex(ord(c)) for c in text if c in ZERO_WIDTH]

    # Invisible format
    report.invisible_format = [hex(ord(c)) for c in text if c in INVISIBLE_FORMAT]

    # Homoglyph detection
    reverse_map = {
        v_char: base
        for base, variants in HOMOGLYPHS.items()
        for v_char in variants
    }
    for i, ch in enumerate(text):
        if ch in reverse_map:
            report.homoglyph_suspects.append({
                "position":   i,
                "char":       ch,
                "codepoint":  hex(ord(ch)),
                "looks_like": reverse_map[ch],
            })

    # Combining mark stacking
    current_stack = 0
    prev_base     = None
    for ch in text:
        cat = unicodedata.category(ch)
        if cat.startswith("M"):
            current_stack += 1
            if prev_base:
                report.combining_mark_counts[prev_base] = (
                    report.combining_mark_counts.get(prev_base, 0) + 1
                )
            report.max_stack_depth = max(report.max_stack_depth, current_stack)
        else:
            current_stack = 0
            prev_base = ch

    # Mixed scripts
    scripts = set()
    for ch in text:
        if unicodedata.category(ch) not in ("Mn", "Mc", "Me", "Cf", "Zs"):
            s = _script_of(ch)
            if s:
                scripts.add(s)
    report.mixed_scripts = sorted(scripts)

    # Normalisation collapse
    try:
        nfc  = unicodedata.normalize("NFC",  text)
        nfkc = unicodedata.normalize("NFKC", text)
        report.normalization_diff = (text != nfc) or (text != nfkc)
    except Exception:
        report.normalization_diff = False

    # Risk score
    score  = 0.0
    score += len(report.bidi_overrides)    * 15.0
    score += len(report.zero_width_chars)  *  3.0
    score += len(report.invisible_format)  *  2.0
    score += len(report.homoglyph_suspects)*  5.0
    score += report.max_stack_depth        *  0.5
    score += (len(report.mixed_scripts) - 1) * 4.0 if len(report.mixed_scripts) > 1 else 0
    score += 5.0 if report.normalization_diff else 0

    report.risk_score = min(round(score, 2), 100.0)

    if report.risk_score == 0:
        report.risk_level = "NONE"
    elif report.risk_score < 10:
        report.risk_level = "LOW"
    elif report.risk_score < 30:
        report.risk_level = "MEDIUM"
    elif report.risk_score < 60:
        report.risk_level = "HIGH"
    else:
        report.risk_level = "CRITICAL"

    return report
