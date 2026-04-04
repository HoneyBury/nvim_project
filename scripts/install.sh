#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "Python 3 is required before bootstrap. Install Python and pip first, then rerun scripts/install.sh." >&2
  exit 1
fi

"$PYTHON_BIN" -m tool prereq-check --path . --project-mode
"$PYTHON_BIN" -m tool bootstrap --group common --group python --group cpp --group nvim --execute --project-mode --skip-link
