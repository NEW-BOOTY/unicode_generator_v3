# Copyright © 2026 Devin B. Royal. All Rights Reserved.

import unicodedata

# Characters that can cause visual spoofing or UI redress attacks
_DANGEROUS = [
    "\u202E",  # RIGHT-TO-LEFT OVERRIDE
    "\u202D",  # LEFT-TO-RIGHT OVERRIDE
    "\u202C",  # POP DIRECTIONAL FORMATTING
    "\u2066",  # LEFT-TO-RIGHT ISOLATE
    "\u2067",  # RIGHT-TO-LEFT ISOLATE
    "\u2069",  # POP DIRECTIONAL ISOLATE
]

class SafetyFilter:

    @staticmethod
    def validate_length(text: str, max_len: int = 4096) -> None:
        if len(text) > max_len:
            raise ValueError(
                f"Output length {len(text)} exceeds maximum allowed {max_len}"
            )

    @staticmethod
    def strip_dangerous(text: str) -> str:
        for ch in _DANGEROUS:
            text = text.replace(ch, "")
        return text

    @staticmethod
    def normalize(text: str, form: str = "NFC") -> str:
        """Return Unicode-normalized form of text."""
        return unicodedata.normalize(form, text)

    @staticmethod
    def audit(text: str) -> dict:
        """Return a safety audit report for the given text."""
        found_dangerous = [ch for ch in _DANGEROUS if ch in text]
        return {
            "length":          len(text),
            "char_count":      len(list(text)),
            "dangerous_found": [hex(ord(c)) for c in found_dangerous],
            "is_safe":         len(found_dangerous) == 0,
        }
