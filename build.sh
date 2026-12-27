#!/usr/bin/env bash
# Build the tidal-dl-max package for PyPI into TIDALDL-PY/dist (cleaned first).
# Needs: pip install build twine. Use another Python with: PYTHON=python3 ./build.sh
set -euo pipefail
cd "$(dirname "$0")/TIDALDL-PY"
PYTHON="${PYTHON:-python}"

rm -rf dist build tidal_dl_max.egg-info

# Both flags: plain `python -m build` makes the wheel from the sdist, which has no README,
# and the PyPI page then shows one line instead of it.
"$PYTHON" -m build --sdist --wheel
"$PYTHON" -m twine check --strict dist/*
