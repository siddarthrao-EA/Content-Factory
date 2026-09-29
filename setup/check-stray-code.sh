#!/usr/bin/env bash
# check-stray-code.sh — list code files that live outside any Git repo.
# Skips hidden folders, installed dependencies and macOS Library,
# because those are installed, not written by hand.
set -u
find "$HOME" \
  \( -type d \( -name '.*' -o -name node_modules -o -name site-packages \
       -o -name venv -o -name '*-env' -o -name __pycache__ \
       -o -name Library -o -name Applications \) -prune \) -o \
  \( -type f \( -name '*.py' -o -name '*.sh' -o -name '*.js' -o -name '*.ts' \
       -o -name '*.jsx' -o -name '*.tsx' -o -name '*.html' -o -name '*.css' \) -print \) \
  2>/dev/null |
while IFS= read -r f; do
  git -C "$(dirname "$f")" rev-parse --is-inside-work-tree >/dev/null 2>&1 || echo "$f"
done
