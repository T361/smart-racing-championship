#!/usr/bin/env bash
# One command, end to end: venv + deps (first run only) -> tests -> headless smoke -> independent audit checks -> launch the game.
# Usage:  bash run.sh            full pipeline, then opens the game window
#         bash run.sh --no-game  everything except the GUI (CI / no display)
#         bash run.sh --quick    skip the ~2 min test suite
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/SmartRacing"
command -v python3 >/dev/null || { echo "python3 (3.10+) is required"; exit 1; }
[ -x .venv/bin/python ] || python3 -m venv .venv
if ! cmp -s requirements.txt .venv/.req_stamp 2>/dev/null; then
  .venv/bin/python -m pip install -q -r requirements.txt && cp requirements.txt .venv/.req_stamp
fi
PY=.venv/bin/python
export SDL_AUDIODRIVER=dummy
if [[ " $* " != *" --quick "* ]]; then echo "== tests =="; $PY -m pytest -q -p no:cacheprovider; fi
echo "== headless smoke =="; SDL_VIDEODRIVER=dummy $PY main.py --smoke
echo "== independent audit checks =="; $PY ../audit/independent_checks.py
echo "== experiment trend fits (from results/raw) =="; $PY ../audit/trend_fit.py
[[ " $* " == *" --no-game "* ]] && { echo "ALL OK (game not launched)"; exit 0; }
echo "== launching game =="; exec $PY main.py
