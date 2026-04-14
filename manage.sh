#!/usr/bin/env bash
# =============================================================================
#  Copyright © 2026 Devin B. Royal. All Rights Reserved.
#
#  Unicode Distortion Engine — Master Management Script
#  Supports: --bootstrap | --build | --run | --heal | --audit | --generate
#            --generate-keys | --docker | --stop | --status
#
#  Works on macOS and Linux. Docker is OPTIONAL — all modes run natively.
# =============================================================================
set -euo pipefail
IFS=$'\n\t'

# ── Colours ───────────────────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; RESET='\033[0m'

# ── Paths ─────────────────────────────────────────────────────────────────────
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SAAS_DIR="$SCRIPT_DIR/unicode_saas"
KEYS_DIR="$SAAS_DIR/keys"
VENV_DIR="$SAAS_DIR/.venv"
LOG_DIR="$SAAS_DIR/logs"
PID_DIR="$SAAS_DIR/.pids"
ENV_FILE="$SCRIPT_DIR/.env"
DASHBOARD_DIR="$SAAS_DIR/dashboard"
TIMESTAMP="$(date '+%Y-%m-%d %H:%M:%S')"

# ── Logging ───────────────────────────────────────────────────────────────────
mkdir -p "$LOG_DIR" "$PID_DIR"
LOG_FILE="$LOG_DIR/manage.log"

log()  { echo -e "${CYAN}[$(date '+%H:%M:%S')]${RESET} $*" | tee -a "$LOG_FILE"; }
ok()   { echo -e "${GREEN}[$(date '+%H:%M:%S')] ✓${RESET} $*" | tee -a "$LOG_FILE"; }
warn() { echo -e "${YELLOW}[$(date '+%H:%M:%S')] ⚠${RESET} $*" | tee -a "$LOG_FILE"; }
err()  { echo -e "${RED}[$(date '+%H:%M:%S')] ✗${RESET} $*" | tee -a "$LOG_FILE"; }
die()  { err "$*"; exit 1; }

banner() {
  echo -e "${BOLD}${CYAN}"
  echo "╔═══════════════════════════════════════════════════════╗"
  echo "║      Unicode Distortion Engine  —  manage.sh          ║"
  echo "║      Copyright © 2026 Devin B. Royal                  ║"
  echo "╚═══════════════════════════════════════════════════════╝"
  echo -e "${RESET}"
}

# ── Python detection ──────────────────────────────────────────────────────────
find_python() {
  for candidate in python3.12 python3.11 python3.10 python3.9 python3; do
    if command -v "$candidate" &>/dev/null; then
      local ver
      ver=$("$candidate" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
      local major minor
      major="${ver%%.*}"; minor="${ver##*.}"
      if [[ "$major" -ge 3 && "$minor" -ge 9 ]]; then
        echo "$candidate"; return 0
      fi
    fi
  done
  die "Python 3.9+ is required. Install from https://python.org"
}

PYTHON="$(find_python)"
log "Python: $PYTHON ($(${PYTHON} --version))"

# ── Idempotent venv ───────────────────────────────────────────────────────────
ensure_venv() {
  if [[ ! -f "$VENV_DIR/bin/activate" ]]; then
    log "Creating virtual environment …"
    "$PYTHON" -m venv "$VENV_DIR"
    ok "venv created at $VENV_DIR"
  fi
  # shellcheck disable=SC1091
  source "$VENV_DIR/bin/activate"
  ok "venv activated"
}

# ── RSA key generation ────────────────────────────────────────────────────────
cmd_generate_keys() {
  log "Generating RSA-4096 key pair …"
  mkdir -p "$KEYS_DIR"
  if [[ -f "$KEYS_DIR/private.pem" ]]; then
    warn "Keys already exist — skipping (delete $KEYS_DIR to regenerate)"
    return
  fi
  if ! command -v openssl &>/dev/null; then
    die "openssl not found. Install openssl and re-run."
  fi
  openssl genrsa -out "$KEYS_DIR/private.pem" 4096 2>/dev/null
  openssl rsa -in "$KEYS_DIR/private.pem" -pubout -out "$KEYS_DIR/public.pem" 2>/dev/null
  chmod 600 "$KEYS_DIR/private.pem"
  chmod 644 "$KEYS_DIR/public.pem"
  ok "RSA-4096 key pair written to $KEYS_DIR"
}

# ── .env scaffold ─────────────────────────────────────────────────────────────
ensure_env() {
  if [[ -f "$ENV_FILE" ]]; then
    ok ".env already exists — skipping scaffold"
    return
  fi
  log "Scaffolding .env …"
  cat > "$ENV_FILE" << 'ENV'
# Copyright © 2026 Devin B. Royal. All Rights Reserved.
# ── JWT ──────────────────────────────────────────────────────────────────
JWT_PRIVATE_KEY_PATH=unicode_saas/keys/private.pem
JWT_PUBLIC_KEY_PATH=unicode_saas/keys/public.pem
JWT_EXPIRE_MINUTES=60
JWT_ISSUER=unicode-saas
JWT_AUDIENCE=unicode-saas-api

# ── Database ─────────────────────────────────────────────────────────────
# SQLite (default, no setup required):
DATABASE_URL=sqlite:///./unicode_saas.db
# PostgreSQL (production):
# DATABASE_URL=postgresql://user:pass@localhost:5432/unicode_saas

# ── Redis (optional — system works without it) ────────────────────────────
REDIS_URL=redis://localhost:6379/0
REDIS_REQUIRED=false

# ── Server ────────────────────────────────────────────────────────────────
API_HOST=0.0.0.0
API_PORT=8000
GATEWAY_PORT=9000

# ── Security ─────────────────────────────────────────────────────────────
BCRYPT_ROUNDS=12
API_KEY_LENGTH=48
RATE_LIMIT_PER_MINUTE=100

# ── Worker ───────────────────────────────────────────────────────────────
WORKER_MAX_RETRIES=3
WORKER_RETRY_DELAY=1.0
DEAD_LETTER_QUEUE=jobs:dead

# ── Observability ─────────────────────────────────────────────────────────
LOG_LEVEL=INFO
ENABLE_METRICS=true
ENV
  ok ".env written — review and edit before production use"
}

# ── Install Python deps ───────────────────────────────────────────────────────
install_deps() {
  log "Installing Python dependencies …"
  pip install --upgrade pip --quiet
  pip install -r "$SCRIPT_DIR/requirements.txt" --quiet
  pip install -r "$SAAS_DIR/requirements.txt"   --quiet
  ok "Python dependencies installed"
}

# ── Bootstrap (idempotent) ────────────────────────────────────────────────────
cmd_bootstrap() {
  log "=== BOOTSTRAP ==="
  ensure_env
  ensure_venv
  install_deps
  cmd_generate_keys
  ok "Bootstrap complete. Edit .env then run:  bash manage.sh --run"
}

# ── Build ─────────────────────────────────────────────────────────────────────
cmd_build() {
  log "=== BUILD ==="
  ensure_venv
  install_deps

  # Run tests
  log "Running smoke tests …"
  if cd "$SCRIPT_DIR" && python -m pytest tests/ -q --tb=short 2>&1 | tee -a "$LOG_FILE"; then
    ok "All tests passed"
  else
    warn "Some tests failed — check $LOG_FILE"
  fi

  # Build dashboard if node is available
  if command -v npm &>/dev/null && [[ -d "$DASHBOARD_DIR" ]]; then
    log "Building React dashboard …"
    cd "$DASHBOARD_DIR"
    npm install --silent
    npm run build --silent
    ok "Dashboard built → $DASHBOARD_DIR/build"
    cd "$SCRIPT_DIR"
  else
    warn "npm not found — skipping dashboard build (install Node.js to enable)"
  fi

  ok "Build complete"
}

# ── PID helpers ───────────────────────────────────────────────────────────────
write_pid() { echo "$1" > "$PID_DIR/$2.pid"; }
read_pid()  { cat "$PID_DIR/$1.pid" 2>/dev/null || echo ""; }

proc_running() {
  local pid="$1"
  [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null
}

stop_proc() {
  local name="$1"
  local pid; pid="$(read_pid "$name")"
  if proc_running "$pid"; then
    log "Stopping $name (pid $pid) …"
    kill -TERM "$pid" && sleep 1
    proc_running "$pid" && kill -KILL "$pid" 2>/dev/null || true
    ok "$name stopped"
  else
    warn "$name not running"
  fi
  rm -f "$PID_DIR/$name.pid"
}

# ── Run (native, no Docker) ───────────────────────────────────────────────────
cmd_run() {
  log "=== RUN (native mode — Docker not required) ==="
  ensure_venv

  # ── Keys must exist ────────────────────────────────────────────────────────
  if [[ ! -f "$KEYS_DIR/private.pem" ]]; then
    warn "RSA keys not found — generating now …"
    cmd_generate_keys
  fi

  cd "$SAAS_DIR"

  # ── API service ────────────────────────────────────────────────────────────
  log "Starting API on port ${API_PORT:-8000} …"
  nohup uvicorn api.main:app \
    --host "${API_HOST:-0.0.0.0}" \
    --port "${API_PORT:-8000}"    \
    --log-level info              \
    >> "$LOG_DIR/api.log" 2>&1 &
  write_pid $! "api"
  ok "API started (pid $!) — logs: $LOG_DIR/api.log"

  sleep 1

  # ── Gateway ────────────────────────────────────────────────────────────────
  log "Starting Gateway on port ${GATEWAY_PORT:-9000} …"
  nohup uvicorn gateway.main:app \
    --host "${API_HOST:-0.0.0.0}" \
    --port "${GATEWAY_PORT:-9000}" \
    --log-level info              \
    >> "$LOG_DIR/gateway.log" 2>&1 &
  write_pid $! "gateway"
  ok "Gateway started (pid $!) — logs: $LOG_DIR/gateway.log"

  # ── Worker ────────────────────────────────────────────────────────────────
  log "Starting Worker …"
  nohup python worker/worker.py \
    >> "$LOG_DIR/worker.log" 2>&1 &
  write_pid $! "worker"
  ok "Worker started (pid $!) — logs: $LOG_DIR/worker.log"

  # ── Dashboard (dev server, optional) ──────────────────────────────────────
  if command -v npm &>/dev/null && [[ -d "$DASHBOARD_DIR/src" ]]; then
    log "Starting Dashboard dev server (port 3000) …"
    cd "$DASHBOARD_DIR"
    nohup npm start >> "$LOG_DIR/dashboard.log" 2>&1 &
    write_pid $! "dashboard"
    ok "Dashboard started (pid $!) — http://localhost:3000"
    cd "$SAAS_DIR"
  fi

  echo ""
  echo -e "${BOLD}${GREEN}All services running:${RESET}"
  echo -e "  API      → http://localhost:${API_PORT:-8000}/docs"
  echo -e "  Gateway  → http://localhost:${GATEWAY_PORT:-9000}"
  echo -e "  Metrics  → http://localhost:${API_PORT:-8000}/metrics"
  echo -e "  Dashboard→ http://localhost:3000  (if npm available)"
  echo ""
  echo -e "  Stop:    ${CYAN}bash manage.sh --stop${RESET}"
  echo -e "  Status:  ${CYAN}bash manage.sh --status${RESET}"
  echo -e "  Audit:   ${CYAN}bash manage.sh --audit${RESET}"
}

# ── Stop ─────────────────────────────────────────────────────────────────────
cmd_stop() {
  log "=== STOP ==="
  for svc in api gateway worker dashboard; do
    stop_proc "$svc"
  done
  ok "All services stopped"
}

# ── Status ────────────────────────────────────────────────────────────────────
cmd_status() {
  log "=== STATUS ==="
  for svc in api gateway worker dashboard; do
    local pid; pid="$(read_pid "$svc")"
    if proc_running "$pid"; then
      ok "$svc  RUNNING  (pid $pid)"
    else
      warn "$svc  STOPPED"
    fi
  done
}

# ── Heal (restart dead services) ──────────────────────────────────────────────
cmd_heal() {
  log "=== HEAL ==="
  for svc in api gateway worker; do
    local pid; pid="$(read_pid "$svc")"
    if ! proc_running "$pid"; then
      warn "$svc is down — restarting …"
      cmd_run
      return
    else
      ok "$svc is healthy (pid $pid)"
    fi
  done
}

# ── Docker mode ───────────────────────────────────────────────────────────────
cmd_docker() {
  log "=== DOCKER ==="
  if ! command -v docker &>/dev/null; then
    die "Docker not found. Use --run for native mode."
  fi
  cmd_generate_keys
  COMPOSE_FILE="$SAAS_DIR/infra/docker/docker-compose.yml"
  docker compose -f "$COMPOSE_FILE" up --build -d
  ok "Docker stack started. Gateway: http://localhost:9000"
}

# ── Audit ─────────────────────────────────────────────────────────────────────
cmd_audit() {
  log "=== SECURITY AUDIT ==="
  local issues=0

  # Check key files
  if [[ ! -f "$KEYS_DIR/private.pem" ]]; then
    err "FAIL: RSA private key missing ($KEYS_DIR/private.pem)"; ((issues++))
  else
    ok  "RSA private key present"
    local perms; perms=$(stat -c "%a" "$KEYS_DIR/private.pem" 2>/dev/null || stat -f "%A" "$KEYS_DIR/private.pem" 2>/dev/null)
    if [[ "$perms" != "600" ]]; then
      warn "Private key permissions are $perms — should be 600"; ((issues++))
    else
      ok "Private key permissions: 600"
    fi
  fi

  if [[ ! -f "$KEYS_DIR/public.pem" ]]; then
    err "FAIL: RSA public key missing"; ((issues++))
  else
    ok "RSA public key present"
  fi

  # Check .env exists
  if [[ ! -f "$ENV_FILE" ]]; then
    err "FAIL: .env not found — run --bootstrap"; ((issues++))
  else
    ok ".env present"
  fi

  # Check for hardcoded secrets in source
  log "Scanning for hardcoded secrets …"
  local pattern='(supersecret|password123|hardcoded|sk-ant-[a-zA-Z0-9]{40,}|SECRET\s*=\s*"[^$])'
  if grep -rE "$pattern" "$SAAS_DIR" \
       --include="*.py" \
       --exclude-dir=".venv" \
       --exclude-dir="__pycache__" 2>/dev/null; then
    err "FAIL: Possible hardcoded secrets detected"; ((issues++))
  else
    ok "No hardcoded secrets detected in Python source"
  fi

  # Check services health (if running)
  log "Checking live service health …"
  if curl -sf "http://localhost:${API_PORT:-8000}/health" &>/dev/null; then
    local version; version=$(curl -sf "http://localhost:${API_PORT:-8000}/health" | python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('version','?'))" 2>/dev/null)
    ok "API healthy (v$version)"
  else
    warn "API not reachable on port ${API_PORT:-8000} (may not be running)"
  fi

  echo ""
  if [[ "$issues" -eq 0 ]]; then
    ok "AUDIT PASSED — $issues issues found"
  else
    err "AUDIT FAILED — $issues issue(s) found (see above)"
    exit 1
  fi
}

# ── Generate (quick CLI wrapper) ───────────────────────────────────────────────
cmd_generate() {
  ensure_venv
  cd "$SCRIPT_DIR"
  python cli.py generate "$@"
}

# ── Help ─────────────────────────────────────────────────────────────────────
usage() {
  echo -e "${BOLD}Usage:${RESET} bash manage.sh <command> [options]"
  echo ""
  echo "Commands:"
  echo "  --bootstrap      Set up venv, install deps, generate keys, scaffold .env"
  echo "  --build          Install deps + run tests + build dashboard"
  echo "  --run            Start all services natively (no Docker required)"
  echo "  --stop           Stop all running services"
  echo "  --status         Show running/stopped status for all services"
  echo "  --heal           Restart any services that have crashed"
  echo "  --audit          Security and configuration audit"
  echo "  --generate       Run the CLI generator (pass --help for options)"
  echo "  --generate-keys  (Re)generate RSA-4096 key pair"
  echo "  --docker         Start full stack via Docker Compose (optional)"
  echo ""
  echo "Examples:"
  echo "  bash manage.sh --bootstrap"
  echo "  bash manage.sh --run"
  echo "  bash manage.sh --generate --profile chaotic --count 5"
  echo "  bash manage.sh --audit"
  echo "  bash manage.sh --heal"
}

# ── Dispatch ──────────────────────────────────────────────────────────────────
banner

if [[ $# -eq 0 ]]; then usage; exit 0; fi

CMD="$1"; shift || true

case "$CMD" in
  --bootstrap)    cmd_bootstrap ;;
  --build)        cmd_build ;;
  --run)          cmd_run ;;
  --stop)         cmd_stop ;;
  --status)       cmd_status ;;
  --heal)         cmd_heal ;;
  --audit)        cmd_audit ;;
  --generate)     cmd_generate "$@" ;;
  --generate-keys)cmd_generate_keys ;;
  --docker)       cmd_docker ;;
  --help|-h)      usage ;;
  *)              err "Unknown command: $CMD"; usage; exit 1 ;;
esac
