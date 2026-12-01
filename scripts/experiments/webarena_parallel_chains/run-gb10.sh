#!/usr/bin/env bash
# Reuse the three verified GB10 replicas for a bounded parallel retry run.
set -euo pipefail
umask 077
run_id=${1:?provide run ID}
task=${2:?provide Shopping task ID}
chains=${3:?provide repeat count}
[[ "$run_id" =~ ^[a-zA-Z0-9_-]+$ ]]
base="$HOME/Documents/WebArenaShopping-RSI"
replicas="$base/parallel-chains-24-274"
run="$base/$run_id"
guest="$base/deps/storefront"
python="$base/deps/venv/bin/python"
server="$PWD/scripts/experiments/webarena_shopping_rsi/serve-guest.sh"
export PYTHONPATH="$PWD"
[[ -f "$server" && -f "$replicas/isolation.json" && "$run" != "$replicas" ]]
mkdir -p "$run"
exec 9>"$guest/experiment.lock"
flock -n 9
systemctl --user is-active --quiet webarena-shopping-rsi
for i in 0 1 2; do
    if systemctl --user is-active --quiet "webarena-chain-lane-$i"; then exit 1; fi
done
if [[ -e "$run/guests" ]]; then
    [[ "$(realpath "$run/guests")" == "$replicas/guests" ]]
else
    ln -s "$replicas/guests" "$run/guests"
fi
if [[ -e "$run/isolation.json" ]]; then
    cmp "$replicas/isolation.json" "$run/isolation.json"
else
    cp "$replicas/isolation.json" "$run/isolation.json"
fi
restore() {
    for lane in "${started_lanes[@]}"; do
        systemctl --user stop "webarena-chain-lane-$lane"
    done
    if ! systemctl --user is-active --quiet webarena-shopping-rsi; then
        systemd-run --user --unit=webarena-shopping-rsi --working-directory="$guest" /bin/bash "$server" 17872 "$guest/monitor.sock"
    fi
    "$python" - "$guest" "$run" <<'PY'
import sys
import tempfile
import time
from pathlib import Path
from scripts.experiments.webarena_shopping_rsi import harness
from scripts.experiments.webarena_shopping_rsi.artifacts import read, write
from scripts.experiments.webarena_shopping_rsi.reset import Store
guest, run = map(Path, sys.argv[1:])
receipt = read(guest / "baseline.json")
with tempfile.TemporaryDirectory() as tmp:
    harness.runtime(guest.parent / "reasoning-bank", Path(tmp), receipt["url"])
    store = Store(receipt["url"], guest / "monitor.sock", guest / "baseline.json")
    for attempt in range(30):
        try:
            store.check()
            break
        except (FileNotFoundError, ConnectionRefusedError):
            time.sleep(1)
    write(run / "original-restored.json", store.restore())
PY
}
started_lanes=()
trap restore EXIT
systemctl --user stop webarena-shopping-rsi
for i in 0 1 2; do
    lane="$replicas/guests/$i"
    systemd-run --user --unit="webarena-chain-lane-$i" -p MemoryHigh=1200M \
        --working-directory="$lane" /bin/bash "$server" "$((17873+i))" "$lane/qmp"
    started_lanes+=("$i")
done
# Allow QEMU cold boots and a recovering native server to settle before collecting a source.
sleep 20
for ((attempt=0; attempt<120; attempt++)); do
    if curl -fsS --max-time 4 http://127.0.0.1:30000/memt/capabilities >/dev/null 2>&1; then break; fi
    sleep 5
done
curl -fsS --max-time 4 http://127.0.0.1:30000/memt/capabilities >/dev/null
"$python" -m scripts.experiments.webarena_parallel_chains "$run" --tasks "$task" --chains "$chains" --extractor-model gpt-6.2-sol
"$python" -m scripts.experiments.webarena_parallel_chains.verify "$run"
