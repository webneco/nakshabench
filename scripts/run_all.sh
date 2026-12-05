#!/usr/bin/env bash
set -euo pipefail
project_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd -- "$project_root"
"${PYTHON:-python3}" -m venv ".venv"
venv_python="$project_root/.venv/bin/python"
"$venv_python" -m pip install -r "requirements.txt"
"$venv_python" -m pip install -e "."
"$project_root/.venv/bin/nakshabench" all "$@"
