# Copyright © 2026 Devin B. Royal. All Rights Reserved.

BASE_GLYPHS = list(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
)

# Combining Diacritical Marks (U+0300–U+036F)
COMBINING_MARKS = [chr(i) for i in range(0x0300, 0x036F)]

# Zero-width characters
ZERO_WIDTH = [
    "\u200B",  # ZERO WIDTH SPACE
    "\u200C",  # ZERO WIDTH NON-JOINER
    "\u200D",  # ZERO WIDTH JOINER
    "\uFEFF",  # ZERO WIDTH NO-BREAK SPACE (BOM)
]

# Extended homoglyph / confusable codepoint map for attack surface analysis
HOMOGLYPHS = {
    "a": ["\u0430", "\u0251", "\u237A"],
    "e": ["\u0435", "\u212E"],
    "i": ["\u0456", "\u04CF", "\u2139"],
    "o": ["\u043E", "\u0D20", "\u03BF"],
    "s": ["\u0455", "\u01BD"],
    "c": ["\u0441", "\u217D"],
    "p": ["\u0440", "\u03C1"],
}

# Bidirectional control characters (stripped by safety; listed for analysis only)
BIDI_CONTROLS = [
    "\u202A",  # LEFT-TO-RIGHT EMBEDDING
    "\u202B",  # RIGHT-TO-LEFT EMBEDDING
    "\u202C",  # POP DIRECTIONAL FORMATTING
    "\u202D",  # LEFT-TO-RIGHT OVERRIDE
    "\u202E",  # RIGHT-TO-LEFT OVERRIDE
    "\u2066",  # LEFT-TO-RIGHT ISOLATE
    "\u2067",  # RIGHT-TO-LEFT ISOLATE
    "\u2069",  # POP DIRECTIONAL ISOLATE
]

# Invisible / format characters useful for fuzzing
INVISIBLE_FORMAT = [
    "\u00AD",  # SOFT HYPHEN
    "\u034F",  # COMBINING GRAPHEME JOINER
    "\u061C",  # ARABIC LETTER MARK
    "\u180E",  # MONGOLIAN VOWEL SEPARATOR
    "\u2060",  # WORD JOINER
    "\u2061",  # FUNCTION APPLICATION
    "\u2062",  # INVISIBLE TIMES
    "\u2063",  # INVISIBLE SEPARATOR
    "\u2064",  # INVISIBLE PLUS
]
