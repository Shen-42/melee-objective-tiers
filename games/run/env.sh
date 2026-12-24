# Sourced by the Makefile and the service. Paths for the emulator runtime and the Python environment.
export MELEE_LOCAL="${MELEE_LOCAL:-$HOME/melee-local}" MELEE_ISO="${MELEE_ISO:-$HOME/roms/melee.iso}"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
export PYTHONPATH="$MELEE_LOCAL/pins:$REPO/games:$REPO/games/probes:$MELEE_LOCAL/src/Faynt-Benchmarks/evaluation"
PY="$MELEE_LOCAL/venv/bin/python"
