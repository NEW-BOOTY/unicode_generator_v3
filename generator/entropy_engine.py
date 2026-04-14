# Copyright © 2026 Devin B. Royal. All Rights Reserved.

import random

class EntropyEngine:
    """Pseudo-random entropy source, optionally seeded for determinism."""

    def __init__(self, seed=None):
        self._rng = random.Random(seed)

    def choice(self, pool):
        if not pool:
            raise ValueError("Cannot choose from an empty pool")
        return self._rng.choice(pool)

    def randint(self, a: int, b: int) -> int:
        return self._rng.randint(a, b)

    def random(self) -> float:
        return self._rng.random()

    def sample(self, pool, k: int):
        return self._rng.sample(pool, k)

    def weighted_choice(self, pool, weights):
        return self._rng.choices(pool, weights=weights, k=1)[0]
