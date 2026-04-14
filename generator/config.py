# Copyright © 2026 Devin B. Royal. All Rights Reserved.

from enum import Enum

class RenderProfile(Enum):
    SAFE       = "safe"
    BALANCED   = "balanced"
    AGGRESSIVE = "aggressive"
    CHAOTIC    = "chaotic"

PROFILE_CONFIG = {
    RenderProfile.SAFE: {
        "max_marks":       3,
        "allow_zero_width": False,
        "entropy":         0.2,
    },
    RenderProfile.BALANCED: {
        "max_marks":       10,
        "allow_zero_width": False,
        "entropy":         0.5,
    },
    RenderProfile.AGGRESSIVE: {
        "max_marks":       30,
        "allow_zero_width": True,
        "entropy":         0.8,
    },
    RenderProfile.CHAOTIC: {
        "max_marks":       100,
        "allow_zero_width": True,
        "entropy":         1.0,
    },
}
