# Copyright © 2026 Devin B. Royal. All Rights Reserved.

from .unicode_pools import COMBINING_MARKS, ZERO_WIDTH, INVISIBLE_FORMAT

class Renderer:
    """CPU-side character distortion renderer."""

    def __init__(self, entropy_engine, config: dict):
        self.engine = entropy_engine
        self.config = config

    def apply_distortion(self, base_char: str) -> str:
        result = base_char
        count = self.engine.randint(1, max(1, self.config["max_marks"]))

        for _ in range(count):
            result += self.engine.choice(COMBINING_MARKS)

        if self.config["allow_zero_width"]:
            if self.engine.randint(0, 1):
                result += self.engine.choice(ZERO_WIDTH)
            # Inject invisible format characters at chaotic entropy
            if self.config["entropy"] >= 1.0 and self.engine.randint(0, 2) == 0:
                result += self.engine.choice(INVISIBLE_FORMAT)

        return result
