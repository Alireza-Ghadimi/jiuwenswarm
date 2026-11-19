#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TUI_DIR="${ROOT_DIR}/jiuwenswarm/channels/tui/frontend"
TUI_ENTRY="${TUI_DIR}/dist/index.js"
START_CMD="${JIUWENSWARM_START_CMD:-${ROOT_DIR}/.venv/bin/jiuwenswarm-start}"
GATEWAY_PORT="${JIUWENSWARM_GATEWAY_PORT:-19001}"
backend_pid=""
log_file=""

cleanup() {
  if [[ -n "$backend_pid" ]]; then
    kill "$backend_pid" 2>/dev/null || true
    wait "$backend_pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if ! command -v node >/dev/null 2>&1; then
  echo "Node.js is required to run the terminal UI." >&2
  exit 1
fi
deps_dir="${TUI_DIR}/node_modules/@mariozechner/pi-tui"
if [[ ! -d "$deps_dir" || ! -f "$TUI_ENTRY" || -n "$(find "$TUI_DIR/src" -type f -newer "$TUI_ENTRY" -print -quit)" ]]; then
  if ! command -v npm >/dev/null 2>&1; then
    echo "npm is required to build the terminal UI." >&2
    exit 1
  fi
  echo "Building the terminal UI..."
  (
    cd "$TUI_DIR"
    if [[ ! -d "$deps_dir" ]]; then
      npm ci --no-audit --no-fund
    fi
    npm run build
  )
fi
if [[ ! -f "$TUI_ENTRY" ]]; then
  echo "The terminal UI build did not create dist/index.js." >&2
  exit 1
fi

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  exec node "$TUI_ENTRY" "$@"
fi

if ! [[ "$GATEWAY_PORT" =~ ^[0-9]+$ ]] || (( 10#$GATEWAY_PORT < 1 || 10#$GATEWAY_PORT > 65535 )); then
  echo "JIUWENSWARM_GATEWAY_PORT must be a TCP port from 1 to 65535." >&2
  exit 2
fi
if [[ ! -x "$START_CMD" ]]; then
  echo "JiuwenSwarm launcher is missing or non-executable at $START_CMD. Run 'uv sync' first." >&2
  exit 1
fi
gateway_listening() {
  (exec 3<>"/dev/tcp/127.0.0.1/$GATEWAY_PORT") 2>/dev/null
}

cd "$ROOT_DIR"
if gateway_listening; then
  echo "Using the existing JiuwenSwarm Gateway on port $GATEWAY_PORT."
else
  log_file="$(mktemp "${TMPDIR:-/tmp}/jiuwenswarm-tui.XXXXXX")"
  echo "Backend log: $log_file"
  "$START_CMD" app >"$log_file" 2>&1 &
  backend_pid=$!
  echo "Starting the JiuwenSwarm backend for the terminal UI..."
  for ((attempt = 0; attempt < 90; attempt++)); do
    if gateway_listening; then
      break
    fi
    if ! kill -0 "$backend_pid" 2>/dev/null; then
      echo "The JiuwenSwarm backend exited during startup:" >&2
      tail -n 30 "$log_file" >&2
      exit 1
    fi
    sleep 1
  done
  if ! gateway_listening; then
    echo "The JiuwenSwarm Gateway did not open port $GATEWAY_PORT within 90 seconds:" >&2
    tail -n 30 "$log_file" >&2
    exit 1
  fi
fi

echo "Connecting terminal UI to ws://127.0.0.1:${GATEWAY_PORT}/tui"
node "$TUI_ENTRY" --url "ws://127.0.0.1:${GATEWAY_PORT}/tui" "$@"
