#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
swarm_py="$HOME/.cache/mem-jiuwen/swarm-venv/bin/python"
for subset in selected full; do
  opts=()
  if [[ "$subset" == selected ]]; then opts+=(--selected); fi
  "$swarm_py" -u run.py answer "${opts[@]}"
  /usr/bin/python3 -u run.py grade "${opts[@]}"
  /usr/bin/python3 -u run.py report "${opts[@]}"
done
