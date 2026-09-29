#!/usr/bin/env bash
# One-time (and safe to re-run) HP setup for the Content Factory.
set -euo pipefail
REPO="$HOME/repos/Content-Factory"
VENV="$HOME/.venvs/factory"
FH="$HOME/factory"

mkdir -p "$FH"/state/runs "$FH"/logs "$FH"/media/datadomine "$FH"/library/music \
         "$FH"/inbox/datadomine "$FH"/inbox/music "$FH"/outbox

if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
fi
"$VENV/bin/pip" install --quiet --upgrade pip
# Editable install: the environment points at the repo's code (a link, not a copy).
"$VENV/bin/pip" install --quiet -e "$REPO"

chmod +x "$REPO"/bin/* "$REPO"/setup/hp/*.sh "$REPO"/setup/*.sh 2>/dev/null || true
echo "HP setup complete."
"$REPO/bin/factory-hp" status
