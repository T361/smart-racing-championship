#!/usr/bin/env bash
# One command: sets up a private virtual environment (first run only) and launches the game.
# Usage: bash run.sh [--smoke]
set -e
cd "$(dirname "$(readlink -f "$0")")"
command -v python3 >/dev/null || { echo "python3 (3.10+) is required"; exit 1; }
if [ ! -x .venv/bin/python ]; then python3 -m venv .venv; fi
STAMP=.venv/.req_stamp
if ! cmp -s requirements.txt "$STAMP" 2>/dev/null; then
  .venv/bin/python -m pip install -q -r requirements.txt && cp requirements.txt "$STAMP"
fi
exec .venv/bin/python main.py "$@"
