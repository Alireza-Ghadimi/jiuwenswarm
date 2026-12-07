#!/bin/bash
set -eu
umask 077
r="$1"
base=$(dirname "$r")
guest="$base/deps/storefront"
exp="$PWD/scripts/experiments"
python="$base/deps/venv/bin/python"
export PYTHONPATH="$PWD" TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
exec 9>"$guest/experiment.lock"
flock -n 9
if [[ -f "$r/capacity-blocked.json" ]]; then exit 0; fi
test -f "$r/launch-ready.json"
"$python" -m scripts.experiments.webarena_full_chains.freeze "$r"
software="$r/software"
lanes=10
if [[ -f "$r/schedule-amendment.json" ]]; then
    cmp "$r/manifest.json" "$r/schedule-3x6/manifest.json"
    "$python" -m scripts.experiments.webarena_full_chains.freeze "$r/schedule-3x6"
    "$python" - "$r" <<'VERIFY'
import sys
from pathlib import Path
from scripts.experiments.webarena_shopping_rsi.artifacts import digest, read
root = Path(sys.argv[1])
if read(root/"schedule-amendment.json")["release_sha256"] != digest(root/"schedule-3x6/launch-ready.json"):
    raise ValueError("Amended scheduler release changed")
VERIFY
    software="$r/schedule-3x6/software"
    lanes=6
fi
if [[ -f "$r/finished.json" ]]; then
    (cd "$software" && PYTHONPATH=. "$python" -m scripts.experiments.webarena_full_chains.completion "$r")
    if [[ -f "$r/finished.json" ]]; then exit 0; fi
fi
for i in {0..9}; do test -f "$r/guests/$i/baseline.json"; done
cleanup() {
    for i in {0..9}; do
        if systemctl --user is-active --quiet "wa-full-lane-$i"; then systemctl --user stop "wa-full-lane-$i" || true; fi
    done
    if ! systemctl --user is-active --quiet webarena-shopping-rsi; then
        systemd-run --user --unit=webarena-shopping-rsi --working-directory="$guest" /bin/bash "$exp/webarena_shopping_rsi/serve-guest.sh" 17872 "$guest/monitor.sock"
    fi
    "$python" - "$r" <<'PY'
import sys,tempfile,time
from pathlib import Path
from scripts.experiments.webarena_shopping_rsi import harness
from scripts.experiments.webarena_shopping_rsi.artifacts import read,write
from scripts.experiments.webarena_shopping_rsi.reset import Store
r=Path(sys.argv[1]); g=r.parent/'deps/storefront'; b=read(g/'baseline.json')
with tempfile.TemporaryDirectory() as tmp:
    harness.runtime(g.parent/'reasoning-bank',Path(tmp),b['url'])
    s=Store(b['url'],g/'monitor.sock',g/'baseline.json')
    for i in range(30):
        try: s.check(); break
        except (OSError,ValueError): time.sleep(1)
    write(r/'original-restored.json',s.restore())
PY
}
trap cleanup EXIT
trap 'exit 143' TERM INT
if systemctl --user is-active --quiet webarena-shopping-rsi; then systemctl --user stop webarena-shopping-rsi; fi
for ((i=0; i<lanes; i++)); do
    lane="$r/guests/$i"
    if ! systemctl --user is-active --quiet "wa-full-lane-$i"; then
        systemctl --user reset-failed "wa-full-lane-$i" 2>/dev/null || true
        systemd-run --user --collect --unit="wa-full-lane-$i" -p SuccessExitStatus=143 -p MemoryHigh=3100M -p MemorySwapMax=96M \
            --working-directory="$lane" /bin/bash "$exp/webarena_full_chains/guest.sh" "$((17910+i))"
    fi
    /usr/bin/python3 - "$lane" "$i" <<'PY'
import time,sys
from pathlib import Path
from scripts.experiments.webarena_shopping_rsi.reset import qmp
lane=Path(sys.argv[1]); port=17910+int(sys.argv[2])
for i in range(90):
    try:
        info=qmp(lane/'qmp',port)
        if info.get('baseline'):
            qmp(lane/'qmp',port,'stop')
            break
    except OSError:pass
    time.sleep(1)
else:raise TimeoutError('Replica did not start')
PY
done
cd "$software"
export PYTHONPATH="$PWD"
"$python" -u -m scripts.experiments.webarena_full_chains.run "$r"
