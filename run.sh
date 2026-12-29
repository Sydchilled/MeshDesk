#!/usr/bin/env bash
# Starts MeshDesk. The first run installs what it needs.
# Add it to the applications menu from the Help tab.
set -e
APP="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
# Kept outside the synced folder on purpose.
VENV="$HOME/.local/share/meshdesk/venv"

if [ ! -f "$VENV/.ready" ] || ! cmp -s "$APP/requirements.txt" "$VENV/.ready"; then
    echo "First run: installing (a few minutes)..."
    python3 -m venv "$VENV"
    "$VENV/bin/pip" install -q -r "$APP/requirements.txt"
    cp "$APP/requirements.txt" "$VENV/.ready"
fi

exec "$VENV/bin/python" -B "$APP/meshdesk.py" "$@"
