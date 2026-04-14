"""
 * Copyright © 2026 Devin B. Royal.
 * All Rights Reserved.

Prometheus metrics instrumentation.
Exposes /metrics endpoint when ENABLE_METRICS=true.
"""
from __future__ import annotations
import logging

logger = logging.getLogger(__name__)

try:
    from prometheus_client import (
        Counter, Histogram, Gauge,
        generate_latest, CONTENT_TYPE_LATEST,
        CollectorRegistry, multiprocess,
        REGISTRY,
    )
    _METRICS_AVAILABLE = True
except ImportError:
    _METRICS_AVAILABLE = False
    logger.warning("prometheus_client not installed — metrics disabled")

if _METRICS_AVAILABLE:
    REQUEST_COUNT = Counter(
        "unicode_saas_requests_total",
        "Total HTTP requests",
        ["method", "endpoint", "status"],
    )
    REQUEST_LATENCY = Histogram(
        "unicode_saas_request_duration_seconds",
        "Request latency in seconds",
        ["endpoint"],
        buckets=[0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
    )
    GENERATION_COUNT = Counter(
        "unicode_saas_generations_total",
        "Total string generation calls",
        ["profile"],
    )
    WORKER_JOBS_PROCESSED = Counter(
        "unicode_saas_worker_jobs_total",
        "Worker jobs processed",
        ["status"],
    )
    ACTIVE_CONNECTIONS = Gauge(
        "unicode_saas_active_connections",
        "Active HTTP connections",
    )


def metrics_response():
    """Return (content, content_type) for the /metrics endpoint."""
    if not _METRICS_AVAILABLE:
        return b"# metrics unavailable\n", "text/plain"
    return generate_latest(REGISTRY), CONTENT_TYPE_LATEST


def record_request(method: str, endpoint: str, status: int, duration: float) -> None:
    if not _METRICS_AVAILABLE:
        return
    REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=str(status)).inc()
    REQUEST_LATENCY.labels(endpoint=endpoint).observe(duration)


def record_generation(profile: str) -> None:
    if not _METRICS_AVAILABLE:
        return
    GENERATION_COUNT.labels(profile=profile).inc()


def record_worker_job(status: str) -> None:
    if not _METRICS_AVAILABLE:
        return
    WORKER_JOBS_PROCESSED.labels(status=status).inc()
