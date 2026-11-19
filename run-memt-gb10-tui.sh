#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export MEMT_RUNTIME_DIR="${MEMT_RUNTIME_DIR:-$HOME/.cache/mem-jiuwen}"
export MEMT_PYTHON="${MEMT_PYTHON:-$MEMT_RUNTIME_DIR/memt-venv/bin/python}"
export JIUWENSWARM_START_CMD="${JIUWENSWARM_START_CMD:-$MEMT_RUNTIME_DIR/swarm-venv/bin/jiuwenswarm-start}"
export PATH="$MEMT_RUNTIME_DIR/bootstrap/bin:$PATH"
export GATEWAY_HOST=127.0.0.1
export MEMT_CHECKPOINT="${MEMT_CHECKPOINT:-$MEMT_RUNTIME_DIR/checkpoint}"
export JIUWENSWARM_TUI_MEMT_HELPER="$root/jiuwenswarm/channels/tui/memt_chat.py"
api=http://127.0.0.1:30000
memt_pid=
startup_started=$SECONDS

startup_status() {
  printf '[Startup %02d:%02d] %s\n' "$(((SECONDS - startup_started) / 60))" \
    "$(((SECONDS - startup_started) % 60))" "$1"
}

memt_stage() {
  awk '
    BEGIN { RS = "[\r\n]"; stage = "Starting MemT and initializing CUDA" }
    /Load weight begin/ { stage = "Loading checkpoint weights" }
    /Multi-thread loading shards:/ && match($0, /[0-9]+\/[0-9]+/) {
      split(substr($0, RSTART, RLENGTH), shards, "/")
      stage = sprintf("Loading checkpoint weights: %d/%d shards (%d%%)",
                      shards[1], shards[2], int(100 * shards[1] / shards[2] + 0.5))
    }
    /Load weight end/ { stage = "Weights loaded. Allocating inference caches" }
    /KV Cache is allocated/ { stage = "Inference cache allocated. Starting the API" }
    /Application startup complete/ { stage = "API started. Waiting for health checks and warmup" }
    END { print stage }
  ' "$log_file"
}

memt_ready() {
  curl --max-time 2 -fsS "$api/memt/capabilities" >/dev/null &&
    curl --max-time 10 -fsS "$api/health" >/dev/null
}

cleanup() {
  if [[ -n "$memt_pid" ]]; then
    kill -- "-$memt_pid" 2>/dev/null || true
    wait "$memt_pid" 2>/dev/null || true
  fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

startup_status "Checking the local MemT client and tokenizer"
if [[ ! -x "$MEMT_PYTHON" ]]; then
  echo "MemT client Python is missing at $MEMT_PYTHON." >&2
  exit 1
fi
for client_file in config.json tokenizer.json tokenizer_config.json chat_template.jinja; do
  if [[ ! -r "$MEMT_CHECKPOINT/$client_file" ]]; then
    echo "Missing MemT client file: $MEMT_CHECKPOINT/$client_file" >&2
    exit 1
  fi
done

if (exec 3<>/dev/tcp/127.0.0.1/30000) 2>/dev/null; then
  startup_status "Checking the MemT server already running on port 30000"
  if ! memt_ready; then
    echo "The server on port 30000 did not pass the MemT health check." >&2
    exit 1
  fi
else
  startup_status "Checking the Python environments and checkpoint files"
  if [[ ! -x "$JIUWENSWARM_START_CMD" ]]; then
    echo "Install the MemT and JiuwenSwarm environments before starting the stack." >&2
    exit 1
  fi
  python3 - "$MEMT_CHECKPOINT" <<'PYTHON'
import json
from pathlib import Path
import sys

checkpoint = Path(sys.argv[1])
index = checkpoint / "model.safetensors.index.json"
if not index.is_file():
    raise SystemExit(f"Missing weight index: {index}")
files = set(json.loads(index.read_text())["weight_map"].values())
missing = sorted(name for name in files if not (checkpoint / name).is_file())
if missing:
    raise SystemExit("Missing checkpoint files: " + ", ".join(missing))
PYTHON
  mkdir -p "$MEMT_RUNTIME_DIR"
  log_file="$(mktemp "$MEMT_RUNTIME_DIR/memt-server.XXXXXX.log")"
  startup_status "Checkpoint files found. Starting MemT. Log: $log_file"
  setsid "$root/memt-1.0/inference/start_memt_nano_gb10.sh" "$MEMT_CHECKPOINT" >"$log_file" 2>&1 &
  memt_pid=$!
  deadline=$((SECONDS + 1800))
  last_stage=
  next_update=$SECONDS
  until memt_ready 2>/dev/null; do
    if ((SECONDS >= deadline)); then
      echo "MemT startup timed out. See $log_file" >&2
      exit 1
    fi
    if ! kill -0 "$memt_pid" 2>/dev/null; then
      server_status=0
      wait "$memt_pid" || server_status=$?
      echo "MemT exited during startup (status $server_status). See $log_file" >&2
      tail -n 40 "$log_file" >&2
      exit 1
    fi
    stage=$(memt_stage)
    if [[ "$stage" != "$last_stage" ]] || ((SECONDS >= next_update)); then
      startup_status "$stage"
      last_stage=$stage
      next_update=$((SECONDS + 15))
    fi
    sleep 2
  done
fi
curl --max-time 10 -fsS "$api/memt/identity" >/dev/null
startup_status "MemT is ready. Configuring JiuwenSwarm"
"$root/configure-local-memt.sh" 30000
startup_status "Native MemT chat enabled. Use /memt status for the snapshot or /memt off for agent tools."
"$root/start-jiuwenswarm-tui.sh" "$@"
