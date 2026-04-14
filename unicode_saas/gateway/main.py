"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

API Gateway — async reverse proxy with Redis-backed rate limiting.
Uses httpx (async) instead of requests (sync) to never block the event loop.
Falls back to in-memory rate limiting when Redis is unavailable.
"""
from __future__ import annotations

import logging
import os
import sys
import time
from collections import defaultdict
from typing import Optional

# ── Path bootstrap ─────────────────────────────────────────────────────────
_SAAS_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _SAAS_ROOT not in sys.path:
    sys.path.insert(0, _SAAS_ROOT)

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse

from config.settings import get_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s — %(message)s",
)
logger   = logging.getLogger(__name__)
settings = get_settings()

API_BASE = f"http://localhost:{settings.API_PORT}"
RATE     = settings.RATE_LIMIT_PER_MINUTE

app = FastAPI(title="Unicode SaaS Gateway", version="3.0.0")

# ── Redis rate limiter (optional) ─────────────────────────────────────────
_redis_client = None
_memory_counts: dict[str, tuple[int, float]] = defaultdict(lambda: (0, time.monotonic()))

async def _get_redis():
    global _redis_client
    if _redis_client is not None:
        return _redis_client
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
        await r.ping()
        _redis_client = r
        logger.info("Gateway: Redis rate limiter connected")
        return r
    except Exception:
        logger.warning("Gateway: Redis unavailable — using in-memory rate limiting")
        return None


async def _check_rate_limit(ip: str) -> None:
    """Raises 429 if the IP exceeds RATE requests/minute."""
    r = await _get_redis()

    if r:
        key   = f"rl:{ip}"
        count = await r.incr(key)
        if count == 1:
            await r.expire(key, 60)
        if count > RATE:
            raise HTTPException(status_code=429, detail="Rate limit exceeded")
    else:
        # In-memory fallback (single-process only)
        now           = time.monotonic()
        count, window = _memory_counts[ip]
        if now - window > 60:
            _memory_counts[ip] = (1, now)
        else:
            _memory_counts[ip] = (count + 1, window)
            if count + 1 > RATE:
                raise HTTPException(status_code=429, detail="Rate limit exceeded")


# ── Async HTTP client (shared, connection-pooled) ─────────────────────────
_http_client: Optional[httpx.AsyncClient] = None


def _client() -> httpx.AsyncClient:
    global _http_client
    if _http_client is None or _http_client.is_closed:
        _http_client = httpx.AsyncClient(base_url=API_BASE, timeout=30.0)
    return _http_client


@app.on_event("shutdown")
async def shutdown():
    if _http_client and not _http_client.is_closed:
        await _http_client.aclose()


# ── Proxy handler ─────────────────────────────────────────────────────────
@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def proxy(path: str, request: Request):
    ip = request.client.host if request.client else "unknown"
    await _check_rate_limit(ip)

    # Forward headers (preserve Authorization / X-API-Key)
    headers = dict(request.headers)
    headers.pop("host", None)

    try:
        body = await request.body()
        upstream = await _client().request(
            method  = request.method,
            url     = f"/{path}",
            headers = headers,
            content = body,
            params  = dict(request.query_params),
        )
        return Response(
            content    = upstream.content,
            status_code= upstream.status_code,
            headers    = dict(upstream.headers),
            media_type = upstream.headers.get("content-type", "application/json"),
        )
    except httpx.ConnectError:
        logger.error("Gateway: upstream unreachable at %s", API_BASE)
        return JSONResponse(status_code=503, content={"detail": "API service unavailable"})
    except httpx.TimeoutException:
        logger.error("Gateway: upstream timeout for %s /%s", request.method, path)
        return JSONResponse(status_code=504, content={"detail": "Upstream timeout"})
