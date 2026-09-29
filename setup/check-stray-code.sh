#!/usr/bin/env bash
# check-stray-code.sh — list code files that live outside any Git repo.
# Skips hidden folders, installed dependencies, installed SDKs and macOS Library,
# because those are installed, not written by hand.
# Skips macOS "._" metadata files (Finder junk, not code).
# Skips files listed in stray-code-ignore.txt (paths relative to the home folder).
set -u
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
IGNORE="$SCRIPT_DIR/stray-code-ignore.txt"
find "$HOME" \
  \( -type d \( -name '.*' -o -name node_modules -o -name site-packages \
       -o -name venv -o -name '*-env' -o -name __pycache__ \
       -o -name Library -o -name Applications -o -name google-cloud-sdk \) -prune \) -o \
  \( -type f ! -name '._*' \( -name '*.py' -o -name '*.sh' -o -name '*.js' -o -name '*.ts' \
       -o -name '*.jsx' -o -name '*.tsx' -o -name '*.html' -o -name '*.css' \) -print \) \
  2>/dev/null |
while IFS= read -r f; do
  git -C "$(dirname "$f")" rev-parse --is-inside-work-tree >/dev/null 2>&1 && continue
  rel="${f#"$HOME"/}"
  [ -f "$IGNORE" ] && grep -Fxq -- "$rel" "$IGNORE" && continue
  echo "$f"
done
