#!/usr/bin/env bash
# Upload the package made by build.sh to PyPI. Twine asks for your API token.
set -euo pipefail
cd "$(dirname "$0")/TIDALDL-PY"
PYTHON="${PYTHON:-python}"

"$PYTHON" -m twine upload dist/*
