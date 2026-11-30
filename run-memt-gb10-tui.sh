#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export MEMT_RUNTIME_DIR="$(realpath -m -- "${MEMT_RUNTIME_DIR:-$HOME/.cache/mem-jiuwen}")"
export MEMT_PYTHON="${MEMT_PYTHON:-$MEMT_RUNTIME_DIR/memt-venv/bin/python}"
export JIUWENSWARM_START_CMD="${JIUWENSWARM_START_CMD:-$MEMT_RUNTIME_DIR/swarm-venv/bin/jiuwenswarm-start}"
export PATH="$MEMT_RUNTIME_DIR/bootstrap/bin:$PATH"
export GATEWAY_HOST=127.0.0.1
export MEMT_CHECKPOINT="${MEMT_CHECKPOINT:-$MEMT_RUNTIME_DIR/checkpoint}"
export JIUWENSWARM_TUI_MEMT_HELPER="$root/jiuwenswarm/channels/tui/memt_chat.py"
api=http://127.0.0.1:30000
unit=memt-gb10.service
log_file="$MEMT_RUNTIME_DIR/memt-gb10.log"
startup_started=$SECONDS

start_hindsight=false
if [[ "${1:-}" == "--hindsight" ]]; then
  start_hindsight=true
  shift
fi

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
  exec "$root/start-jiuwenswarm-tui.sh" "$@"
fi

startup_status() {
  printf '[Startup %02d:%02d] %s\n' "$(((SECONDS - startup_started) / 60))" \
    "$(((SECONDS - startup_started) % 60))" "$1"
}

memt_stage() {
  if [[ ! -r "$log_file" ]]; then
    echo "Waiting for $unit to become ready"
    return
  fi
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

service_running() {
  case "$(systemctl --user show "$unit" --property=ActiveState --value 2>/dev/null)" in
    active|activating) return 0 ;;
    *) return 1 ;;
  esac
}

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

start_memt_service() {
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
  (umask 077 && touch "$log_file")
  startup_status "Checkpoint files found. Starting $unit. Log: $log_file"
  # The user manager owns the GPU process across terminal and TUI exits.
  # Its unit name also serializes concurrent attempts to start the model.
  if ! systemd-run --user --unit="$unit" --collect --service-type=exec --working-directory="$PWD" \
      --setenv=MEMT_PYTHON --setenv=MEMT_RUNTIME_DIR --setenv=PATH \
      --property="StandardOutput=truncate:$log_file" --property=StandardError=inherit \
      --expand-environment=no -- "$root/memt-1.0/inference/start_memt_nano_gb10.sh" "$MEMT_CHECKPOINT"; then
    service_running || return 1
  fi
}

if ! service_running && (exec 3<>/dev/tcp/127.0.0.1/30000) 2>/dev/null; then
  startup_status "Checking the existing MemT server on port 30000"
  if ! memt_ready; then
    echo "The server on port 30000 did not pass the MemT health check." >&2
    exit 1
  fi
else
  if service_running; then
    startup_status "Reusing $unit. Checking readiness"
  else
    start_memt_service
  fi
  deadline=$((SECONDS + 1800))
  last_stage=
  next_update=$SECONDS
  until memt_ready 2>/dev/null; do
    if ((SECONDS >= deadline)); then
      echo "MemT startup timed out. See $log_file" >&2
      exit 1
    fi
    if ! service_running; then
      echo "$unit exited during startup. See $log_file" >&2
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
if [[ "$start_hindsight" == true ]]; then
  startup_status "Checking the local Hindsight memory service"
  "$root/start-hindsight-gb10.sh"
fi
startup_status "Native MemT chat enabled. Use /memt list to see memories, /memt use <name> to switch, or /memt off for agent tools."
"$root/start-jiuwenswarm-tui.sh" "$@"
