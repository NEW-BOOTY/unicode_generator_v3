# Unicode Distortion Engine v3

Copyright © 2026 Devin B. Royal. All Rights Reserved.

---

## What's New in v3

| Area | Before (v2) | Now (v3) |
|------|-------------|----------|
| JWT | HS256, hardcoded `"supersecret"` | **RS256**, key files, expiry, issuer/audience |
| Passwords | Stored **plaintext** | **bcrypt** (12 rounds) |
| API auth | Unauthenticated endpoints | **All endpoints require** JWT or API key |
| API key comparison | `filter_by(key=k)` (timing attack) | `secrets.compare_digest` (constant-time) |
| Gateway HTTP client | `requests` (sync, blocks event loop) | **httpx async** (non-blocking) |
| Rate limiting | Redis-only (crashes if Redis down) | Redis + **in-memory fallback** |
| Worker | `while True` with no error handling | **Retry + dead-letter queue + graceful shutdown** |
| DB passwords | Plaintext column | **Hashed column**, bcrypt |
| DB engine | Duplicated in `core/generator.py` | **Imports shared engine** — zero duplication |
| Docker | Required to run | **Optional** — fully native via `manage.sh --run` |
| Config | Hardcoded everywhere | **All env-var driven** via `config/settings.py` |
| Migrations | `create_all()` (dev only) | **Alembic** migrations |
| Dashboard | API key in URL query param | **Authorization header** only |
| K8s | No resource limits, no probes | Limits, liveness/readiness, HPA, secrets mount |

---

## Quickstart (no Docker required)

```bash
# 1. Bootstrap — sets up venv, installs deps, generates RSA keys, scaffolds .env
bash manage.sh --bootstrap

# 2. Review and edit .env (especially DATABASE_URL for production)
nano .env

# 3. Start all services natively
bash manage.sh --run

# 4. Open API docs
open http://localhost:8000/docs
```

## All Commands

```bash
bash manage.sh --bootstrap      # first-time setup (idempotent)
bash manage.sh --build          # install + test + build dashboard
bash manage.sh --run            # start API, gateway, worker (no Docker)
bash manage.sh --stop           # stop all services
bash manage.sh --status         # show running/stopped status
bash manage.sh --heal           # restart crashed services
bash manage.sh --audit          # security audit
bash manage.sh --generate-keys  # (re)generate RSA-4096 key pair
bash manage.sh --docker         # start via Docker Compose (optional)
bash manage.sh --generate --profile chaotic --count 5
```

## Architecture

```
unicode_generator/          ← Core distortion engine (shared)
│   generator/              ← UnicodeGenerator, entropy, renderer, safety
│   analyzer/               ← Attack surface analysis
│   ai_entropy/             ← Claude API entropy shaping
│   gpu/                    ← CUDA/NumPy GPU renderer
│   api/                    ← Core FastAPI REST service
│   cli.py                  ← CLI interface
│   tests/                  ← Smoke tests
│
unicode_saas/               ← SaaS layer (imports core — no duplication)
│   config/settings.py      ← All config from environment variables
│   auth/
│   │   jwt.py              ← RS256 JWT (env key files, expiry, iss/aud)
│   │   password.py         ← bcrypt hashing
│   │   apikey.py           ← Key lifecycle, constant-time comparison
│   │   dependencies.py     ← FastAPI auth dependency injectors
│   api/main.py             ← Hardened SaaS API (auth on every endpoint)
│   gateway/main.py         ← Async reverse proxy + rate limiting
│   worker/worker.py        ← Job worker with retry + dead-letter queue
│   core/generator.py       ← Thin adapter importing shared engine
│   db/
│   │   models.py           ← User, APIKey, GenerationJob (bcrypt passwords)
│   │   session.py          ← SQLAlchemy session factory (SQLite/Postgres)
│   migrations/             ← Alembic migration environment
│   dashboard/              ← React dashboard (JWT auth, dark themed)
│   observability/          ← Prometheus metrics
│   infra/
│       docker/             ← Dockerfile, docker-compose.yml, Caddyfile
│       k8s/                ← Deployment, Service, HPA
│
manage.sh                   ← Master script: bootstrap/build/run/heal/audit
.env.example                ← Environment variable template
```

## Security Architecture

- **JWT**: RS256, RSA-4096 keys, 60-min expiry, issuer + audience validation
- **Passwords**: bcrypt (12 rounds) — never stored or logged plaintext
- **API keys**: `secrets.token_urlsafe(48)`, constant-time comparison
- **Gateway**: async httpx proxy, Redis-backed rate limiting (in-memory fallback)
- **Worker**: exponential backoff retry, dead-letter queue, graceful SIGTERM
- **No hardcoded secrets**: everything reads from `.env` / key files

## Optional: Docker

```bash
bash manage.sh --docker
# Gateway:    http://localhost:9000
# API docs:   http://localhost:8000/docs
# Prometheus: http://localhost:9090
```

## Optional: PostgreSQL

Change `DATABASE_URL` in `.env`:
```
DATABASE_URL=postgresql://user:pass@localhost:5432/unicode_saas
```

Run migrations:
```bash
cd unicode_saas && alembic upgrade head
```
