#!/usr/bin/env bash
# Launch Shiftbound with the project's virtual environment.
#
# Usage: ./run.sh [options]    e.g. ./run.sh --max-frames 600
# Every argument is forwarded unchanged to `python -m shiftbound`.
set -euo pipefail

# Repository root: the directory containing this script (symlinks resolved).
ROOT="$(cd -- "$(dirname -- "$(readlink -f -- "${BASH_SOURCE[0]}")")" && pwd)"
PYTHON="$ROOT/.venv/bin/python"

print_setup_help() {
    cat >&2 <<EOF

Set it up from the repository root:

    cd "$ROOT"
    python3 -m venv .venv
    .venv/bin/python -m pip install -e ".[dev]"

Then run ./run.sh again. See README.md ("Installation") for details.
EOF
}

if [[ ! -x "$PYTHON" ]]; then
    echo "run.sh: error: no usable virtual environment at $ROOT/.venv" >&2
    print_setup_help
    exit 1
fi

# Run from the repository root so `-m shiftbound` always resolves to this
# checkout, never to a same-named module in the caller's directory.
cd -- "$ROOT"

if ! "$PYTHON" -c 'import importlib.util, sys; sys.exit(importlib.util.find_spec("pygame") is None)'; then
    echo "run.sh: error: the virtual environment at $ROOT/.venv is missing its dependencies (pygame-ce)" >&2
    print_setup_help
    exit 1
fi

exec "$PYTHON" -m shiftbound "$@"
