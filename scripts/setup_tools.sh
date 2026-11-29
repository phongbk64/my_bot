#!/usr/bin/env bash
set -euo pipefail
TASK_ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
/usr/bin/python3 -m venv "$TASK_ROOT/.venv-tools"
"$TASK_ROOT/.venv-tools/bin/python" -m pip install --disable-pip-version-check -r "$TASK_ROOT/requirements-tools.txt"
printf '\nBag conversion tool ready. Run: ./calib convert INPUT.bag OUTPUT_DIRECTORY\n'
