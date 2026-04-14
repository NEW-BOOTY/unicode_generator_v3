"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

Unicode SaaS — primary API service.
All generation endpoints require authentication (Bearer JWT or X-API-Key).
Admin endpoints require JWT with role=admin.

Run locally:
    cd unicode_saas && uvicorn api.main:app --reload
"""
from __future__ import annotations

import logging
import os
import sys
import time
import uuid
from typing import Optional

# ── Path bootstrap ─────────────────────────────────────────────────────────
_SAAS_ROOT   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ENGINE_ROOT = os.path.dirname(_SAAS_ROOT)
for _p in (_ENGINE_ROOT, _SAAS_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from auth.dependencies import require_jwt_or_api_key, require_admin
from auth.apikey       import create_api_key, revoke_api_key, list_user_keys
from auth.password     import hash_password, verify_password
from auth.jwt          import create_token
from db.session        import init_db, get_db_dep
from db.models         import User, GenerationJob
from core.generator    import generate_batch
from observability.metrics import metrics_response, record_request, record_generation
from config.settings   import get_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
)
logger   = logging.getLogger(__name__)
settings = get_settings()

# ── App ────────────────────────────────────────────────────────────────────
app = FastAPI(
    title       = "Unicode SaaS API",
    description = "Secure Unicode distortion as a service.",
    version     = "3.0.0",
    docs_url    = "/docs",
    redoc_url   = "/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins  = ["*"],
    allow_methods  = ["GET", "POST", "DELETE"],
    allow_headers  = ["*"],
)


# ── Startup ────────────────────────────────────────────────────────────────
@app.on_event("startup")
def startup():
    init_db()
    logger.info("Unicode SaaS API started (DB ready)")


# ── Instrumentation middleware ─────────────────────────────────────────────
@app.middleware("http")
async def instrument(request: Request, call_next):
    t0       = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - t0
    record_request(
        method   = request.method,
        endpoint = request.url.path,
        status   = response.status_code,
        duration = duration,
    )
    return response


# ── Models ─────────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email:    str = Field(..., min_length=5,  max_length=255)
    password: str = Field(..., min_length=10, max_length=128)


class LoginRequest(BaseModel):
    email:    str
    password: str


class GenerateRequest(BaseModel):
    profile: str           = Field("balanced")
    length:  int           = Field(5,  ge=1, le=200)
    count:   int           = Field(1,  ge=1, le=100)
    seed:    Optional[int] = None

    @field_validator("profile")
    @classmethod
    def valid_profile(cls, v):
        if v not in {"safe", "balanced", "aggressive", "chaotic"}:
            raise ValueError("profile must be safe|balanced|aggressive|chaotic")
        return v


class CreateKeyRequest(BaseModel):
    label: str = Field("", max_length=255)


# ── Auth endpoints ─────────────────────────────────────────────────────────
@app.post("/auth/register", status_code=status.HTTP_201_CREATED, tags=["Auth"])
def register(req: RegisterRequest, db=Depends(get_db_dep)):
    existing = db.query(User).filter_by(email=req.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        email    = req.email,
        password = hash_password(req.password),
        role     = "user",
    )
    db.add(user)
    db.flush()
    logger.info("Registered new user email=%s", req.email)
    return {"id": user.id, "email": user.email, "role": user.role}


@app.post("/auth/login", tags=["Auth"])
def login(req: LoginRequest, db=Depends(get_db_dep)):
    user = db.query(User).filter_by(email=req.email, is_active=True).first()
    if not user or not verify_password(req.password, user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(user.id, role=user.role)
    logger.info("Login success user_id=%s", user.id)
    return {"access_token": token, "token_type": "bearer", "role": user.role}


# ── API Key management ─────────────────────────────────────────────────────
@app.post("/keys", tags=["API Keys"])
def issue_key(
    req:     CreateKeyRequest,
    payload: dict = Depends(require_jwt_or_api_key),
    db=Depends(get_db_dep),
):
    user_id = payload["sub"]
    key     = create_api_key(user_id=user_id, label=req.label)
    return {"api_key": key, "note": "Store this key securely — it will not be shown again."}


@app.get("/keys", tags=["API Keys"])
def my_keys(payload: dict = Depends(require_jwt_or_api_key), db=Depends(get_db_dep)):
    keys = list_user_keys(payload["sub"])
    return [
        {"id": k.id, "label": k.label, "active": k.active,
         "usage": k.usage, "created_at": k.created_at}
        for k in keys
    ]


@app.delete("/keys/{key_id}", tags=["API Keys"])
def revoke_key(
    key_id:  str,
    payload: dict = Depends(require_jwt_or_api_key),
):
    ok = revoke_api_key(
        key_id              = key_id,
        requesting_user_id  = payload["sub"],
        is_admin            = payload.get("role") == "admin",
    )
    if not ok:
        raise HTTPException(status_code=404, detail="Key not found or permission denied")
    return {"revoked": key_id}


# ── Generation endpoints (auth required) ───────────────────────────────────
@app.post("/generate", tags=["Generate"])
def generate(
    req:     GenerateRequest,
    payload: dict = Depends(require_jwt_or_api_key),
):
    try:
        outputs = generate_batch(
            profile = req.profile,
            length  = req.length,
            count   = req.count,
            seed    = req.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    record_generation(req.profile)
    return {
        "outputs":  outputs,
        "profile":  req.profile,
        "length":   req.length,
        "count":    req.count,
        "user":     payload.get("sub"),
    }


@app.post("/jobs", tags=["Async Jobs"])
def enqueue_job(
    req:     GenerateRequest,
    payload: dict = Depends(require_jwt_or_api_key),
    db=Depends(get_db_dep),
):
    """Enqueue an async generation job (processed by the worker)."""
    import json
    job = GenerationJob(
        user_id = payload.get("sub"),
        profile = req.profile,
        length  = req.length,
        status  = "pending",
    )
    db.add(job)
    db.flush()

    # Push to Redis if available, else fall back to immediate sync generation
    try:
        import redis as _redis
        from config.settings import get_settings as _gs
        r = _redis.from_url(_gs().REDIS_URL, socket_connect_timeout=2)
        r.rpush("jobs", json.dumps({"job_id": job.id, "length": req.length, "profile": req.profile}))
        return {"job_id": job.id, "status": "queued"}
    except Exception:
        # Redis unavailable — run inline
        outputs         = generate_batch(profile=req.profile, length=req.length, count=1)
        job.result      = outputs[0]
        job.status      = "done"
        return {"job_id": job.id, "status": "done", "result": outputs[0]}


@app.get("/jobs/{job_id}", tags=["Async Jobs"])
def job_result(
    job_id:  str,
    payload: dict = Depends(require_jwt_or_api_key),
    db=Depends(get_db_dep),
):
    job = db.query(GenerationJob).filter_by(id=job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.user_id != payload.get("sub") and payload.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Access denied")
    return {"job_id": job.id, "status": job.status, "result": job.result, "error": job.error}


# ── Admin endpoints ────────────────────────────────────────────────────────
@app.get("/admin/users", tags=["Admin"])
def list_users(_admin: dict = Depends(require_admin), db=Depends(get_db_dep)):
    users = db.query(User).all()
    return [{"id": u.id, "email": u.email, "role": u.role, "active": u.is_active} for u in users]


@app.delete("/admin/users/{user_id}", tags=["Admin"])
def deactivate_user(
    user_id: str,
    _admin:  dict = Depends(require_admin),
    db=Depends(get_db_dep),
):
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    return {"deactivated": user_id}


# ── Observability ──────────────────────────────────────────────────────────
@app.get("/metrics", tags=["Observability"], include_in_schema=False)
def metrics():
    body, ctype = metrics_response()
    return Response(content=body, media_type=ctype)


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "service": "unicode-saas-api", "version": "3.0.0"}
