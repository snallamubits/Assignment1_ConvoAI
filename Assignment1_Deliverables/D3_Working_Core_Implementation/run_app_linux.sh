#!/usr/bin/env bash
# One-click start for Linux: validates Python (>= 3.12), creates .venv on first run,
# installs dependencies, then opens the Streamlit UI at http://localhost:8501.
# Works without any API key (offline NLP path). For an LLM provider: cp .env.example .env, add the key.
# Override interpreter with: PYTHON=/path/to/python3.12 ./run_app_linux.sh
set -euo pipefail
cd "$(dirname "$0")"

MIN_MAJOR=3
MIN_MINOR=12
CHECK="import sys; sys.exit(0 if sys.version_info[:2] >= ($MIN_MAJOR, $MIN_MINOR) else 1)"

# ---- Locate a suitable system Python ----
PY=""
if [ -n "${PYTHON:-}" ]; then
  PY="$PYTHON"
else
  for c in python3.12 python3.13 python3.14 python3 python; do
    if command -v "$c" >/dev/null 2>&1 && "$c" -c "$CHECK" >/dev/null 2>&1; then
      PY="$c"
      break
    fi
  done
fi

if [ -z "$PY" ] || ! command -v "$PY" >/dev/null 2>&1; then
  echo "ERROR: Python $MIN_MAJOR.$MIN_MINOR+ not found." >&2
  echo "Install it (e.g. sudo apt install python3.12 python3.12-venv) or set PYTHON=/path/to/python3.12" >&2
  exit 1
fi
if ! "$PY" -c "$CHECK" >/dev/null 2>&1; then
  echo "ERROR: $PY is older than Python $MIN_MAJOR.$MIN_MINOR: $("$PY" --version 2>&1)" >&2
  exit 1
fi
echo "Using $("$PY" --version 2>&1) ($PY)"

# ---- First-run setup ----
if [ ! -d .venv ]; then
  echo "Creating virtual environment and installing dependencies..."
  if ! "$PY" -m venv .venv; then
    rm -rf .venv
    echo "ERROR: venv creation failed. On Debian/Ubuntu: sudo apt install python3-venv" >&2
    exit 1
  fi
  # shellcheck disable=SC1091
  source .venv/bin/activate
  if ! { pip install --quiet --upgrade pip && pip install --quiet -r requirements.txt && pip install --quiet -e .; }; then
    echo "ERROR: dependency install failed; removing incomplete .venv." >&2
    deactivate || true
    rm -rf .venv
    exit 1
  fi
else
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi

exec streamlit run src/recurtrack/ui/streamlit_app.py "$@"
