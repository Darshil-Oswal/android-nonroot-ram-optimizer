# Contributing

Thank you for helping expand the **Non-Root Performance Optimizer** safely for more **Vivo / iQOO** models and additional Android OEMs (**Xiaomi / Redmi / POCO HyperOS**, **Realme UI / ColorOS / OxygenOS**, **Samsung One UI**, **Motorola Hello UI**).

Because this project runs directly on users' daily-driver phones (often containing UPI, banking, and government ID apps), **safety comes before aggressive debloating**. Every PR and package addition must adhere strictly to the rules below.

---

## Mandatory Safety Rules

All contributions must follow [`.agents/rules/adb-safety.md`](.agents/rules/adb-safety.md) and [`.agents/rules/oem-fallbacks.md`](.agents/rules/oem-fallbacks.md):

1. **Zero Root & Zero `/system` Modification:**
   - Every command must run strictly under standard `adb` (`uid=2000` shell) or Shizuku.
   - Never use `su`, `/system` remounts, root-only `sysctl`/`lmkd` tweaks, or hardcoded `service call package <N>` binder transaction indices.
2. **Respect the Immutable Blacklist (`registry/critical_blacklist.json`):**
   - Never uninstall, disable, or suspend core Android OS components, biometrics, or critical OEM power/system daemons (`com.vivo.sps`, `com.vivo.daemonService`, `com.vivo.pem`, `com.vivo.abe`, `com.vivo.vivo3rdalgoservice`, `com.vivo.aiengine`, etc.).
   - Always preserve dynamic launcher protection (`cmd shortcut get-default-launcher`).
3. **Never Break UPI, Banking, Govt IDs, or Play Integrity:**
   - Never restrict `com.google.android.gms`, `com.google.android.gsf`, or `com.android.vending`, and never disable Phenotype sync globally.
   - Never apply `RUN_ANY_IN_BACKGROUND ignore` or `restricted` standby buckets to UPI, banking, DigiLocker/mAadhaar, messaging, work, or 2FA apps.
4. **No Placebo or Broken Android 14–16 Commands:**
   - Do **not** use `cmd appops set <pkg> BOOT_COMPLETED ignore` (not a valid AOSP AppOp; fails with `Unknown operation string`).
   - Do **not** use `deny` for Tier-3 background AppOps — always use `ignore` so persistent OEM services do not crash-restart in a loop.
   - Do **not** pass empty strings `""` in PowerShell `adb shell settings put` commands; use `settings delete <namespace> <key>`.
5. **Never Commit Personal Device Data:**
   - Never commit files inside `snapshots/` or raw dumps containing personal app lists, serial numbers, or account info.

---

## Architecture Overview

- [`registry/critical_blacklist.json`](registry/critical_blacklist.json) — Hard-protected system packages, OEM critical daemons, and protected user-app exact/keyword whitelists.
- [`registry/oem_vivo_iqoo.json`](registry/oem_vivo_iqoo.json) — Verified Vivo & iQOO package registry (`OriginOS 6`, `Funtouch OS 14/15/16`).
- [`backend/`](backend/) — Zero-dependency Python 3.10+ ADB engine, diagnostics parser, 3-tier fallback optimizer, JSON snapshot/rollback engine, Shizuku/PowerShell exporter, and local web server (`127.0.0.1:8765`).
- [`frontend/`](frontend/) — Zero-build local web dashboard (`index.html`, `styles.css`, `app.js`).
- [`scripts/`](scripts/) — Pre-built standalone Shizuku (`.sh`) and Windows PowerShell (`.ps1`) scripts.
- [`tests/`](tests/) — Unit tests covering blacklist enforcement, 3-tier escalation, diagnostics parsing, and script exports.

---

## Adding Packages to `registry/oem_vivo_iqoo.json` (or New OEM Registries)

### 1. Registry Entry Schema

Every package entry in `registry/*.json` must follow this schema:

```json
{
  "package_name": "com.example.oembloat",
  "label": "Human-Readable App Name",
  "category": "OEM Bloat",
  "typical_ram_mb": 64,
  "safety_tier": "SAFE",
  "presets": ["balanced", "aggressive_4gb"],
  "recommended_action": "pm_uninstall_user_0",
  "known_side_effects": "Clear description of what stops working (or 'None.')."
}
```

**Allowed field values:**
- `safety_tier`:
  - `SAFE` — Safe for general users; no core OS dependency.
  - `OEM_LOCKED_CHOKE_ONLY` — OEM blocks uninstall/disable (`DELETE_FAILED_USER_RESTRICTED` or `SecurityException`); apply Tier-3 AppOps/standby/app-link choke only.
  - `CAUTION` — Optional removal/disable (e.g., Google App, Android Auto, Assistant); include clear user-facing trade-offs in `known_side_effects`.
- `presets`: One or more of `"safe_light"`, `"balanced"`, `"aggressive_4gb"`.
- `recommended_action`:
  - `"pm_uninstall_user_0"` (auto-escalates to Tier 2 then Tier 3 on OEM errors)
  - `"tier2_disable_and_suspend"` / `"tier2_disable_only"`
  - `"tier3_choke"` / `"tier3_choke_plus_applinks"` / `"tier3_choke_plus_telemetry"` / `"tier3_choke_no_fgs_loop"` / `"light_choke_only"`
  - `"optional_manual_only"`

### 2. Required Verification on a Real Device

Before submitting a package or a new OEM registry (e.g., `registry/oem_xiaomi_hyperos.json`, `registry/oem_samsung_oneui.json`, `registry/oem_realme_coloros.json`):

1. **Inspect RAM & Role:** Verify the process in `adb shell dumpsys meminfo` and confirm it is not the active launcher (`adb shell cmd shortcut get-default-launcher`), biometrics, dialer, or Play Integrity dependency.
2. **Test the 3-Tier Outcome:** Run `adb shell pm uninstall -k --user 0 <pkg>` (or `pm disable-user` / `cmd appops set`) and record whether the OEM allows Tier 1, requires Tier 2, or enforces `DELETE_FAILED_USER_RESTRICTED` (Tier 3).
3. **Reboot Test:** Reboot the phone once and confirm zero bootloops, zero `SystemUI` crashes, and working calls, Wi-Fi/5G, camera, biometrics, and UPI apps.
4. **Verify Rollback:** Confirm `adb shell cmd package install-existing <pkg>` (for Tier 1) or `pm enable` + `cmd appops reset <pkg>` restores the package cleanly.

Don't have time to write a PR? Use the **[Device & OEM Bloatware Report](.github/ISSUE_TEMPLATE/device-report.md)** issue template to submit your `pm list packages -s` and `dumpsys meminfo` output.

---

## Running Tests Locally

Always run the unit test suite after any backend, registry, or script change:

```bash
python -m unittest discover -s tests -v
```

If you modify `launch.sh` or scripts under `scripts/`, verify shell syntax as well:

```bash
bash -n launch.sh
```
