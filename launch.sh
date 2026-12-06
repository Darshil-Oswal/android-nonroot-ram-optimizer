#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "================================================================"
echo "  Vivo & iQOO Non-Root Performance Optimizer (Zero-Dependency)"
echo "================================================================"
echo

# --- 1. Check Python 3.10+ ---
if ! command -v python3 >/dev/null 2>&1; then
  echo "[ERROR] python3 was not found."
  echo
  echo "Install Python 3.10+ and try again:"
  echo "  macOS:         brew install python"
  echo "  Ubuntu/Debian: sudo apt update && sudo apt install -y python3"
  echo "  Arch:          sudo pacman -S python"
  exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  PY_VER="$(python3 -c 'import sys; print(sys.version.split()[0])')"
  echo "[ERROR] Python 3.10+ is required (found Python $PY_VER)."
  echo "Please upgrade Python 3 and re-run ./launch.sh."
  exit 1
fi

PY_VER="$(python3 -c 'import sys; print(sys.version.split()[0])')"
echo "[OK] Python $PY_VER detected."

# --- 2. Check ADB (./platform-tools/adb, ./bin/adb, or PATH) ---
ADB_BIN=""
if [[ -x "$SCRIPT_DIR/platform-tools/adb" ]]; then
  ADB_BIN="$SCRIPT_DIR/platform-tools/adb"
elif [[ -x "$SCRIPT_DIR/bin/adb" ]]; then
  ADB_BIN="$SCRIPT_DIR/bin/adb"
elif command -v adb >/dev/null 2>&1; then
  ADB_BIN="$(command -v adb)"
fi

if [[ -z "$ADB_BIN" ]]; then
  echo "[ERROR] Android Platform Tools (adb) was not found."
  echo
  echo "Install ADB and try again:"
  echo "  macOS:         brew install android-platform-tools"
  echo "  Ubuntu/Debian: sudo apt update && sudo apt install -y adb"
  echo "  Or extract official platform-tools into: $SCRIPT_DIR/platform-tools/adb"
  echo "  Download: https://developer.android.com/tools/releases/platform-tools"
  exit 1
fi

echo "[OK] ADB detected: $ADB_BIN"
echo
echo "Starting local dashboard at http://127.0.0.1:8765 ..."
echo "(Press Ctrl+C to stop the server)"
echo

exec python3 start.py
