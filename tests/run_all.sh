#!/usr/bin/env bash
# Run every test. From the repo root:  bash tests/run_all.sh
# The quick tests need only Python with PyYAML and requests. The last one draws real clips: it needs Manim,
# FFmpeg, OpenTimelineIO and the theme's fonts, so on the HP run it as:
#   FACTORY_VISUALS_PYTHON=~/visuals-env/bin/python PYTHONPATH=. ~/.venvs/factory/bin/python tests/test_visuals_assembly.py
set -e
cd "$(dirname "$0")/.."
PY=${PYTHON:-python3}
for t in textfix rules engine ingest scenes metadata voice storyboard visual_kit; do PYTHONPATH=. "$PY" tests/test_$t.py; done
if [ "${1:-}" = "--all" ]; then PYTHONPATH=. "$PY" tests/test_visuals_assembly.py; fi
