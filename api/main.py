# Copyright © 2026 Devin B. Royal. All Rights Reserved.
#
# FastAPI REST microservice for the Unicode Distortion Engine.
#
# Run from inside unicode_generator/:
#   uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload

from __future__ import annotations

import sys
import os
import logging
from typing import Optional

# ── Ensure the project root is on sys.path so absolute imports work ────────
_HERE = os.path.dirname(os.path.abspath(__file__))          # .../unicode_generator/api
_ROOT = os.path.dirname(_HERE)                               # .../unicode_generator
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title       = "Unicode Distortion Engine API",
    description = "Generate, analyze, and fuzz-test distorted Unicode strings.",
    version     = "2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins  = ["*"],
    allow_methods  = ["*"],
    allow_headers  = ["*"],
)

# ── Absolute imports (no relative dots) ────────────────────────────────────
def _get_generator():
    from generator.generator import UnicodeGenerator
    return UnicodeGenerator

def _get_analyzer():
    from analyzer.attack_surface import analyze
    return analyze

def _get_safety():
    from generator.safety import SafetyFilter
    return SafetyFilter

def _get_fuzzer():
    from fuzzer.browser_fuzzer import BrowserFuzzer
    return BrowserFuzzer

def _get_gpu_info():
    from gpu.gpu_renderer import backend_info
    return backend_info

def _get_shaper():
    from ai_entropy.shaper import AIEntropyShaper
    return AIEntropyShaper


# ── Request / Response Models ──────────────────────────────────────────────

class GenerateRequest(BaseModel):
    profile:  str           = Field("balanced", description="safe|balanced|aggressive|chaotic")
    length:   int           = Field(5,  ge=1, le=200)
    seed:     Optional[int] = Field(None)
    use_gpu:  bool          = Field(True)
    count:    int           = Field(1,  ge=1, le=100)

    @field_validator("profile")
    @classmethod
    def valid_profile(cls, v):
        valid = {"safe", "balanced", "aggressive", "chaotic"}
        if v not in valid:
            raise ValueError(f"profile must be one of {valid}")
        return v


class GenerateResponse(BaseModel):
    outputs:   list[str]
    profile:   str
    length:    int
    seed:      Optional[int]
    gpu_used:  bool


class TextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=4096)


class FuzzRequest(BaseModel):
    url:      str
    payloads: list[str] = Field(..., min_length=1, max_length=50)
    selector: str       = Field("body")
    headless: bool      = Field(True)


class AIShapeRequest(BaseModel):
    profile: str           = Field("balanced")
    seed:    Optional[int] = Field(None)
    goal:    str           = Field("maximize visual confusion while remaining renderable")
    api_key: Optional[str] = Field(None)


# ── Endpoints ──────────────────────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "service": "Unicode Distortion Engine API v2"}


@app.get("/gpu/info", tags=["GPU"])
def gpu_info():
    return _get_gpu_info()()


@app.post("/generate", response_model=GenerateResponse, tags=["Generate"])
def generate(req: GenerateRequest):
    Gen = _get_generator()
    try:
        gen     = Gen(profile=req.profile, seed=req.seed, use_gpu=req.use_gpu)
        outputs = gen.generate_batch(count=req.count, length=req.length)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return GenerateResponse(
        outputs  = outputs,
        profile  = req.profile,
        length   = req.length,
        seed     = req.seed,
        gpu_used = req.use_gpu,
    )


@app.post("/analyze", tags=["Analyze"])
def analyze_text(req: TextRequest):
    import dataclasses
    analyze = _get_analyzer()
    return dataclasses.asdict(analyze(req.text))


@app.post("/safety/audit", tags=["Safety"])
def safety_audit(req: TextRequest):
    return _get_safety()().audit(req.text)


@app.post("/safety/strip", tags=["Safety"])
def safety_strip(req: TextRequest):
    SF      = _get_safety()
    cleaned = SF.strip_dangerous(req.text)
    return {"original_length": len(req.text), "cleaned": cleaned, "cleaned_length": len(cleaned)}


@app.post("/fuzz", tags=["Fuzzing"])
async def fuzz(req: FuzzRequest):
    Fuzzer  = _get_fuzzer()
    fuzzer  = Fuzzer(req.url, selector=req.selector, headless=req.headless)
    results = await fuzzer.run(req.payloads)
    return {
        "report":  fuzzer.report(results),
        "results": [r.to_dict() for r in results],
    }


@app.post("/ai/shape", tags=["AI Entropy"])
def ai_shape(req: AIShapeRequest):
    Gen    = _get_generator()
    Shaper = _get_shaper()
    try:
        gen    = Gen(profile=req.profile, seed=req.seed)
        shaper = Shaper(gen, api_key=req.api_key)
        rec    = shaper.shape(goal=req.goal)
    except EnvironmentError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    return {"recommendation": rec}


@app.get("/profiles", tags=["Generate"])
def list_profiles():
    from generator.config import PROFILE_CONFIG, RenderProfile
    return {p.value: cfg for p, cfg in PROFILE_CONFIG.items()}
