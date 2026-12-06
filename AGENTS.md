# Vivo & iQOO Non-Root Performance Optimizer

Universal, zero-root ADB & Shizuku optimizer built specifically to rescue 4GB–6GB RAM Vivo & iQOO smartphones (OriginOS 6, Funtouch OS 14/15/16) from RAM starvation, swap thrashing, and background app kills—while keeping Google Play Integrity, UPI apps, banking apps, and government IDs 100% functional.

## Architecture
- `registry/` — Immutable bootloop-prevention blacklist (`critical_blacklist.json`) and verified Vivo/iQOO package database (`oem_vivo_iqoo.json`).
- `backend/` — Zero-dependency Python 3.10+ ADB engine, diagnostics parser, 3-tier fallback optimizer, JSON snapshot/rollback engine, Shizuku script exporter, and local web server (`127.0.0.1:8765`).
- `frontend/` — Zero-build web dashboard (`index.html`, `styles.css`, `app.js`) served by `backend/server.py`.
- `scripts/` — Pre-built standalone Shizuku (`.sh`) and Windows PowerShell (`.ps1`) scripts for users who prefer direct execution.
- `tests/` — Unit tests verifying safety invariants, fallback logic, and script exports.

## Mandatory Rules
1. Follow `.agents/rules/adb-safety.md` and `.agents/rules/oem-fallbacks.md` at all times.
2. Run `python -m unittest discover -s tests -v` after any backend or registry modification.
3. Never commit personal device dumps inside `snapshots/`.
