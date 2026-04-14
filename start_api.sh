#!/usr/bin/env bash
set -euo pipefail

PYTHON=""
for candidate in python3 python3.12 python3.11 python3.10 python3.9; do
  if command -v "$candidate" &>/dev/null; then
    PYTHON="$candidate"
    break
  fi
done
[[ -z "$PYTHON" ]] && { echo "ERROR: python3 not found."; exit 1; }

PY_VER=$($PYTHON -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
USER_BIN="$HOME/Library/Python/$PY_VER/bin"
ALT_BIN="$($PYTHON -m site --user-base 2>/dev/null)/bin"
export PATH="$USER_BIN:$ALT_BIN:/usr/local/bin:/opt/homebrew/bin:$PATH"

if command -v uvicorn &>/dev/null; then
  UVICORN_CMD="uvicorn"
else
  UVICORN_CMD="$PYTHON -m uvicorn"
fi

echo "Python : $PYTHON ($PY_VER)"
echo "Uvicorn: $UVICORN_CMD"
echo "Docs   : http://localhost:8000/docs"
echo ""

exec $UVICORN_CMD api.main:app --host 0.0.0.0 --port 8000 --reload
