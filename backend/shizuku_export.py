"""Generate standalone Shizuku (.sh) and Windows PowerShell (.ps1) scripts."""

from __future__ import annotations

import json
from typing import Literal

from .adb_engine import ROOT_DIR

REGISTRY_PATH = ROOT_DIR / "registry" / "oem_vivo_iqoo.json"
VALID_PRESETS = ("safe_light", "balanced", "aggressive_4gb")


def _load_targets(preset: str) -> list[dict]:
    if preset not in VALID_PRESETS:
        raise ValueError(f"Invalid preset '{preset}'. Expected one of {VALID_PRESETS}.")
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    return [p for p in data["packages"] if preset in p.get("presets", [])]


def generate_shizuku_sh(preset: Literal["safe_light", "balanced", "aggressive_4gb"] = "balanced") -> str:
    """Generate a phone-only POSIX shell script runnable via Shizuku (aShell / Termux + rish)."""
    targets = _load_targets(preset)
    lines = [
        "#!/system/bin/sh",
        f"# Vivo & iQOO Non-Root Optimizer — Shizuku Script (Preset: {preset})",
        "# Run inside aShell (with Shizuku) or Termux + rish. No PC or root required.",
        "",
        "echo '[1/4] Applying 3-Tier Debloat & Chokes...'",
        "",
        "is_present() {",
        '  pm path "$1" >/dev/null 2>&1',
        "}",
        "",
        "choke_pkg() {",
        '  PKG="$1"',
        '  MODE="$2"',
        '  if [ "$MODE" = "light" ]; then',
        '    cmd appops set "$PKG" RUN_ANY_IN_BACKGROUND ignore 2>/dev/null',
        '    cmd appops set "$PKG" WAKE_LOCK ignore 2>/dev/null',
        '    am set-standby-bucket "$PKG" restricted 2>/dev/null',
        "    return",
        "  fi",
        '  cmd appops set "$PKG" RUN_IN_BACKGROUND ignore 2>/dev/null',
        '  cmd appops set "$PKG" RUN_ANY_IN_BACKGROUND ignore 2>/dev/null',
        '  cmd appops set "$PKG" WAKE_LOCK ignore 2>/dev/null',
        '  cmd appops set "$PKG" SCHEDULE_EXACT_ALARM ignore 2>/dev/null',
        '  cmd appops set "$PKG" POST_NOTIFICATION ignore 2>/dev/null',
        '  cmd appops set "$PKG" TOAST_WINDOW ignore 2>/dev/null',
        '  if [ "$MODE" != "no_overlay" ]; then',
        '    cmd appops set "$PKG" SYSTEM_ALERT_WINDOW ignore 2>/dev/null',
        "  fi",
        '  am set-standby-bucket "$PKG" restricted 2>/dev/null',
        '  am make-uid-idle --user 0 "$PKG" 2>/dev/null',
        '  am force-stop "$PKG" 2>/dev/null',
        '  cmd jobscheduler cancel "$PKG" 2>/dev/null',
        "}",
        "",
        "debloat_pkg() {",
        '  PKG="$1"',
        '  if ! is_present "$PKG"; then',
        '    echo "[SKIP] $PKG (not installed on ROM)"',
        "    return",
        "  fi",
        '  OUT=$(pm uninstall -k --user 0 "$PKG" 2>&1)',
        '  if echo "$OUT" | grep -q "Success"; then',
        '    echo "[UNINSTALLED] $PKG"',
        "  else",
        '    DOUT=$(pm disable-user --user 0 "$PKG" 2>&1)',
        '    if echo "$DOUT" | grep -q "disabled"; then',
        '      pm suspend --user 0 "$PKG" 2>/dev/null',
        '      am force-stop "$PKG" 2>/dev/null',
        '      echo "[DISABLED] $PKG"',
        "    else",
        '      choke_pkg "$PKG" "full"',
        '      echo "[CHOKED] $PKG"',
        "    fi",
        "  fi",
        "}",
        "",
    ]

    for item in targets:
        pkg = item["package_name"]
        act = item["recommended_action"]
        if act == "light_choke_only":
            lines.append(f'is_present "{pkg}" && choke_pkg "{pkg}" "light" && echo "[LIGHT_CHOKED] {pkg}"')
        elif act.startswith("tier3"):
            mode = "no_overlay" if act == "tier3_choke_no_fgs_loop" else "full"
            lines.append(f'if is_present "{pkg}"; then')
            lines.append(f'  choke_pkg "{pkg}" "{mode}"')
            if act == "tier3_choke_plus_applinks":
                lines.append(f'  pm set-app-links-allowed --user 0 --package "{pkg}" false 2>/dev/null')
                lines.append(f'  pm set-app-links --package "{pkg}" 0 all 2>/dev/null')
            if act == "tier3_choke_plus_telemetry":
                lines.append(f'  cmd appops set "{pkg}" GET_USAGE_STATS ignore 2>/dev/null')
                lines.append(f'  cmd appops set "{pkg}" READ_DEVICE_IDENTIFIERS ignore 2>/dev/null')
            lines.append(f'  echo "[CHOKED] {pkg}"')
            lines.append("fi")
        elif act == "tier2_disable_only":
            lines.append(f'if is_present "{pkg}"; then')
            lines.append(f'  DOUT=$(pm disable-user --user 0 "{pkg}" 2>&1)')
            lines.append('  if echo "$DOUT" | grep -q "disabled"; then')
            lines.append(f'    am force-stop "{pkg}" 2>/dev/null')
            lines.append(f'    echo "[DISABLED] {pkg}"')
            lines.append("  else")
            lines.append(f'    choke_pkg "{pkg}" "full"')
            lines.append(f'    echo "[CHOKED] {pkg}"')
            lines.append("  fi")
            lines.append("fi")
        else:
            lines.append(f'debloat_pkg "{pkg}"')

    lines.extend(
        [
            "",
            "echo '[2/4] Applying Cached Apps Freezer & OS Tweaks...'",
            "device_config put activity_manager_native_boot use_freezer true",
            "settings put global cached_apps_freezer enabled",
            "settings put global ble_scan_always_enabled 0",
            "settings put global wifi_scan_always_enabled 0",
            "settings put global send_action_app_error 0",
            "settings put global network_improve_plan 0",
            "settings put global nip_agree 0",
            "settings put global window_animation_scale 0.5",
            "settings put global transition_animation_scale 0.5",
            "settings put global animator_duration_scale 0.5",
        ]
    )
    if preset == "aggressive_4gb":
        lines.extend(
            [
                "settings delete secure assistant 2>/dev/null",
                "settings delete secure voice_interaction_service 2>/dev/null",
            ]
        )
    lines.extend(
        [
            "",
            "echo '[3/4] Trimming App Caches...'",
            "pm trim-caches 128G 2>/dev/null",
            "",
            "echo '[4/4] Done! Reboot your phone and ensure Extended RAM + Origin Island are OFF in Settings.'",
        ]
    )
    return "\n".join(lines) + "\n"


def generate_windows_ps1(preset: Literal["safe_light", "balanced", "aggressive_4gb"] = "balanced") -> str:
    """Generate a standalone Windows PowerShell ADB optimizer script."""
    targets = _load_targets(preset)
    pkg_list = ",\n    ".join(f'@{{ pkg = "{i["package_name"]}"; action = "{i["recommended_action"]}" }}' for i in targets)
    assistant_block = ""
    if preset == "aggressive_4gb":
        assistant_block = """
& adb @adbArgs shell settings delete secure assistant | Out-Null
& adb @adbArgs shell settings delete secure voice_interaction_service | Out-Null"""

    return f"""# Vivo & iQOO Non-Root ADB Optimizer (Preset: {preset})
$ErrorActionPreference = "Continue"

$adbArgs = @()
if ($env:ANDROID_SERIAL) {{
    $adbArgs = @("-s", $env:ANDROID_SERIAL)
}} else {{
    $connected = (& adb devices) | Select-String "\\tdevice$"
    if (-not $connected) {{
        Write-Error "No authorized ADB device found. Enable USB Debugging and reconnect."
        exit 1
    }}
    if ($connected.Count -gt 1) {{
        Write-Error "Multiple ADB devices detected. Set `$env:ANDROID_SERIAL before running."
        exit 1
    }}
}}

$targets = @(
    {pkg_list}
)

function Test-PkgPresent($pkg) {{
    $p = (& adb @adbArgs shell pm path $pkg 2>$null | Out-String).Trim()
    return ($p -match "^package:")
}}

function Choke-Pkg($pkg, $action) {{
    $ops = @("RUN_IN_BACKGROUND","RUN_ANY_IN_BACKGROUND","WAKE_LOCK","SCHEDULE_EXACT_ALARM","POST_NOTIFICATION","TOAST_WINDOW")
    if ($action -in @("tier3_choke","tier3_choke_plus_applinks")) {{ $ops += "SYSTEM_ALERT_WINDOW" }}
    if ($action -eq "light_choke_only") {{ $ops = @("RUN_ANY_IN_BACKGROUND","WAKE_LOCK") }}
    foreach ($op in $ops) {{ & adb @adbArgs shell cmd appops set $pkg $op ignore 2>$null }}
    if ($action -eq "tier3_choke_plus_applinks") {{
        & adb @adbArgs shell pm set-app-links-allowed --user 0 --package $pkg false 2>$null
        & adb @adbArgs shell pm set-app-links --package $pkg 0 all 2>$null
    }}
    if ($action -eq "tier3_choke_plus_telemetry") {{
        & adb @adbArgs shell cmd appops set $pkg GET_USAGE_STATS ignore 2>$null
        & adb @adbArgs shell cmd appops set $pkg READ_DEVICE_IDENTIFIERS ignore 2>$null
    }}
    & adb @adbArgs shell am set-standby-bucket $pkg restricted 2>$null
    if ($action -ne "light_choke_only") {{
        & adb @adbArgs shell am make-uid-idle --user 0 $pkg 2>$null
        & adb @adbArgs shell am force-stop $pkg 2>$null
        & adb @adbArgs shell cmd jobscheduler cancel $pkg 2>$null
    }}
}}

foreach ($t in $targets) {{
    $p = $t.pkg; $a = $t.action
    if (-not (Test-PkgPresent $p)) {{
        Write-Host "[SKIP] $p (not installed on ROM)"
        continue
    }}
    if ($a -like "tier3*" -or $a -eq "light_choke_only") {{
        Choke-Pkg $p $a
        Write-Host "[CHOKED] $p"
    }} elseif ($a -eq "tier2_disable_only") {{
        $d = (& adb @adbArgs shell pm disable-user --user 0 $p 2>&1 | Out-String)
        if ($d -match "disabled") {{ & adb @adbArgs shell am force-stop $p 2>$null; Write-Host "[DISABLED] $p" }}
        else {{ Choke-Pkg $p "tier3_choke"; Write-Host "[CHOKED] $p" }}
    }} else {{
        $u = (& adb @adbArgs shell pm uninstall -k --user 0 $p 2>&1 | Out-String)
        if ($u -match "Success") {{ Write-Host "[UNINSTALLED] $p" }}
        else {{
            $d = (& adb @adbArgs shell pm disable-user --user 0 $p 2>&1 | Out-String)
            if ($d -match "disabled") {{
                & adb @adbArgs shell pm suspend --user 0 $p 2>$null
                & adb @adbArgs shell am force-stop $p 2>$null
                Write-Host "[DISABLED] $p"
            }} else {{
                Choke-Pkg $p "tier3_choke"
                Write-Host "[CHOKED] $p"
            }}
        }}
    }}
}}

& adb @adbArgs shell device_config put activity_manager_native_boot use_freezer true
& adb @adbArgs shell settings put global cached_apps_freezer enabled
& adb @adbArgs shell settings put global ble_scan_always_enabled 0
& adb @adbArgs shell settings put global wifi_scan_always_enabled 0
& adb @adbArgs shell settings put global send_action_app_error 0
& adb @adbArgs shell settings put global network_improve_plan 0
& adb @adbArgs shell settings put global nip_agree 0
& adb @adbArgs shell settings put global window_animation_scale 0.5
& adb @adbArgs shell settings put global transition_animation_scale 0.5
& adb @adbArgs shell settings put global animator_duration_scale 0.5{assistant_block}
& adb @adbArgs shell pm trim-caches 128G
Write-Host "Done! Reboot recommended."
"""
