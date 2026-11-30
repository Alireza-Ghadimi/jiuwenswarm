#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
py="$HOME/.cache/mem-jiuwen/memt-venv/bin/python"
# The GB10 exposes a single native write transaction slot.
"$py" -u smoke.py memt
exec "$py" -u ingest.py memt
