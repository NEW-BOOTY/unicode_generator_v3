# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# Multi-stage build — minimal final image

FROM python:3.12-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl openssl \
    && rm -rf /var/lib/apt/lists/*

# ── deps stage ────────────────────────────────────────────────────────────
FROM base AS deps
COPY unicode_saas/requirements.txt /tmp/saas-req.txt
COPY requirements.txt             /tmp/engine-req.txt
RUN pip install --no-cache-dir -r /tmp/engine-req.txt \
 && pip install --no-cache-dir -r /tmp/saas-req.txt

# ── runtime stage ─────────────────────────────────────────────────────────
FROM base AS runtime
COPY --from=deps /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=deps /usr/local/bin            /usr/local/bin

COPY . /app
WORKDIR /app/unicode_saas

# Generate RSA keys if not mounted
RUN mkdir -p keys && \
    openssl genrsa -out keys/private.pem 4096 2>/dev/null && \
    openssl rsa -in keys/private.pem -pubout -out keys/public.pem 2>/dev/null

EXPOSE 8000 9000
