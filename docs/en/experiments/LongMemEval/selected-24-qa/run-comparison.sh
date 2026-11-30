#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
swarm_py="$HOME/.cache/mem-jiuwen/swarm-venv/bin/python"
"$swarm_py" -u compare.py tensor
"$swarm_py" -u recall.py
"$swarm_py" -u compare.py hindsight
"$swarm_py" -u compare.py both
/usr/bin/python3 -u compare.py grade
/usr/bin/python3 -u report.py
