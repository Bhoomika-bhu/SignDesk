#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || python3 -m venv .venv
[ -f .venv/installed.ok ] || { .venv/bin/python -m pip install -r requirements.txt && touch .venv/installed.ok; }
.venv/bin/python scripts/get_tracking.py
echo "Open http://localhost:5000 in Chrome or Edge"
.venv/bin/python app.py
