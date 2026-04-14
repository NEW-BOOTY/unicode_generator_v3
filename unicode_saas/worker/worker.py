"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

Async job worker with:
- Exponential-backoff retry (up to WORKER_MAX_RETRIES attempts)
- Dead-letter queue for permanently failed jobs
- DB status updates on every state transition
- Graceful shutdown on SIGTERM / SIGINT
- Redis-optional: polls DB directly when Redis is unavailable
"""
from __future__ import annotations

import json
import logging
import os
import signal
import sys
import time

# ── Path bootstrap ─────────────────────────────────────────────────────────
_SAAS_ROOT   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ENGINE_ROOT = os.path.dirname(_SAAS_ROOT)
for _p in (_ENGINE_ROOT, _SAAS_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from config.settings import get_settings
from db.session      import get_db, init_db
from db.models       import GenerationJob
from core.generator  import generate_batch
from observability.metrics import record_worker_job

logging.basicConfig(
    level   = logging.INFO,
    format  = "%(asctime)s %(levelname)-8s worker — %(message)s",
)
logger   = logging.getLogger(__name__)
settings = get_settings()

_RUNNING = True


def _handle_signal(sig, frame):
    global _RUNNING
    logger.info("Worker: shutdown signal received (%s)", sig)
    _RUNNING = False


signal.signal(signal.SIGTERM, _handle_signal)
signal.signal(signal.SIGINT,  _handle_signal)


# ── Redis connection (optional) ────────────────────────────────────────────
def _get_redis():
    try:
        import redis
        r = redis.from_url(settings.REDIS_URL, socket_connect_timeout=2)
        r.ping()
        return r
    except Exception:
        return None


# ── Job processor ──────────────────────────────────────────────────────────
def process_job(job_data: dict) -> str:
    """Run the generation and return the result string."""
    return generate_batch(
        profile = job_data.get("profile", "balanced"),
        length  = job_data.get("length", 5),
        count   = 1,
    )[0]


def handle_job(job_data: dict, r=None) -> None:
    """Execute one job with retry logic and DB status tracking."""
    job_id = job_data.get("job_id")
    if not job_id:
        logger.warning("Worker: malformed job payload (no job_id): %s", job_data)
        return

    for attempt in range(1, settings.WORKER_MAX_RETRIES + 1):
        try:
            with get_db() as db:
                job = db.query(GenerationJob).filter_by(id=job_id).first()
                if not job:
                    logger.warning("Worker: job %s not found in DB — skipping", job_id)
                    return
                job.status  = "processing"
                job.retries = attempt - 1

            result      = process_job(job_data)

            with get_db() as db:
                job         = db.query(GenerationJob).filter_by(id=job_id).first()
                if job:
                    job.result  = result
                    job.status  = "done"

            record_worker_job("done")
            logger.info("Worker: job %s completed (attempt %d)", job_id, attempt)
            return

        except Exception as exc:
            delay = settings.WORKER_RETRY_DELAY * (2 ** (attempt - 1))
            logger.error(
                "Worker: job %s failed on attempt %d/%d: %s — retrying in %.1fs",
                job_id, attempt, settings.WORKER_MAX_RETRIES, exc, delay,
            )
            if attempt < settings.WORKER_MAX_RETRIES:
                time.sleep(delay)

    # All retries exhausted — move to dead-letter
    logger.error("Worker: job %s permanently failed — sending to dead-letter queue", job_id)
    with get_db() as db:
        job = db.query(GenerationJob).filter_by(id=job_id).first()
        if job:
            job.status = "dead"
            job.error  = f"Failed after {settings.WORKER_MAX_RETRIES} attempts"

    if r:
        r.rpush(settings.DEAD_LETTER_QUEUE, json.dumps(job_data))

    record_worker_job("dead")


# ── Main loop ──────────────────────────────────────────────────────────────
def run_worker_redis(r) -> None:
    logger.info("Worker started (Redis mode) — listening on 'jobs'")
    while _RUNNING:
        item = r.blpop("jobs", timeout=2)
        if item:
            _, raw = item
            try:
                job_data = json.loads(raw)
            except json.JSONDecodeError as exc:
                logger.error("Worker: invalid JSON in queue: %s", exc)
                continue
            handle_job(job_data, r=r)


def run_worker_db_poll() -> None:
    """DB polling fallback when Redis is not available."""
    logger.info("Worker started (DB polling mode) — Redis not available")
    while _RUNNING:
        with get_db() as db:
            jobs = db.query(GenerationJob).filter_by(status="pending").limit(5).all()
            for job in jobs:
                job.status = "processing"

        for job in jobs:
            handle_job(
                {"job_id": job.id, "profile": job.profile, "length": job.length},
            )

        time.sleep(1.0)  # Poll interval


def main() -> None:
    init_db()
    r = _get_redis()
    if r:
        run_worker_redis(r)
    else:
        run_worker_db_poll()
    logger.info("Worker: shutdown complete")


if __name__ == "__main__":
    main()
