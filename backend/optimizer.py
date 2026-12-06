"""7-Layer Non-Root Optimization Engine with 3-Tier OEM Fallback and Safety Guards."""

from __future__ import annotations

import json
import time
from functools import lru_cache
from typing import Any, Callable, Optional

from .adb_engine import AdbClient, ROOT_DIR, sanitize_error
from .diagnostics import collect_diagnostics
from .rollback import create_snapshot, update_snapshot_mutations

REGISTRY_DIR = ROOT_DIR / "registry"
VALID_PRESETS = ("safe_light", "balanced", "aggressive_4gb")

TIER3_BASE_OPS = [
    "RUN_IN_BACKGROUND",
    "RUN_ANY_IN_BACKGROUND",
    "WAKE_LOCK",
    "SCHEDULE_EXACT_ALARM",
    "POST_NOTIFICATION",
    "TOAST_WINDOW",
]


@lru_cache(maxsize=1)
def load_blacklist() -> dict[str, Any]:
    return json.loads((REGISTRY_DIR / "critical_blacklist.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_registry() -> dict[str, Any]:
    return json.loads((REGISTRY_DIR / "oem_vivo_iqoo.json").read_text(encoding="utf-8"))


def get_hard_blacklist_set(active_launcher: Optional[str] = None) -> set[str]:
    bl = load_blacklist()
    blocked = set(bl.get("core_android_never_touch", [])) | set(bl.get("vivo_iqoo_critical_never_touch", []))
    if active_launcher:
        blocked.add(active_launcher)
    return blocked


def is_protected_user_app(
    pkg: str,
    extra_whitelist: Optional[set[str]] = None,
    bl: Optional[dict[str, Any]] = None,
) -> bool:
    bl_data = bl if bl is not None else load_blacklist()
    protected = set(bl_data.get("protected_user_app_exact", []))
    if extra_whitelist:
        protected |= extra_whitelist
    if pkg in protected:
        return True
    lower = pkg.lower()
    return any(kw in lower for kw in bl_data.get("protected_user_app_keywords", []))


def apply_tier3_choke(
    adb: AdbClient,
    serial: Optional[str],
    pkg: str,
    action: str,
    log: Callable[[str], None],
) -> str:
    """Neutralize OEM-locked packages via AppOps, app-links, idle state, and job cancel."""
    ops = list(TIER3_BASE_OPS)
    if action in ("tier3_choke", "tier3_choke_plus_applinks"):
        ops.append("SYSTEM_ALERT_WINDOW")
    if action == "tier3_choke_plus_telemetry":
        ops.extend(["GET_USAGE_STATS", "READ_DEVICE_IDENTIFIERS"])
    if action == "light_choke_only":
        ops = ["RUN_ANY_IN_BACKGROUND", "WAKE_LOCK"]

    ok_count = 0
    for op in ops:
        res = adb.shell(["cmd", "appops", "set", pkg, op, "ignore"], serial=serial)
        if res.ok:
            ok_count += 1

    if action == "tier3_choke_plus_applinks":
        adb.shell(["pm", "set-app-links-allowed", "--user", "0", "--package", pkg, "false"], serial=serial)
        adb.shell(["pm", "set-app-links", "--package", pkg, "0", "all"], serial=serial)

    adb.shell(["am", "set-standby-bucket", pkg, "restricted"], serial=serial)
    if action != "light_choke_only":
        adb.shell(["am", "make-uid-idle", "--user", "0", pkg], serial=serial)
        adb.shell(["am", "force-stop", pkg], serial=serial)
        adb.shell(["cmd", "jobscheduler", "cancel", pkg], serial=serial)

    if ok_count == 0:
        log(f"[WARN] {pkg}: AppOps returned no successes; check ADB connection.")
        return "tier3_partial"

    log(f"[TIER3_CHOKE] {pkg} ({action})")
    return "tier3_choked"


def neutralize_package(
    adb: AdbClient,
    serial: Optional[str],
    pkg: str,
    recommended_action: str,
    blacklist: set[str],
    log: Callable[[str], None],
) -> dict[str, str]:
    """Execute package neutralization with strict blacklist enforcement and 3-tier fallback."""
    if pkg in blacklist:
        log(f"[BLOCKED] Refused to modify critical package: {pkg}")
        return {"package": pkg, "status": "blocked_by_safety", "detail": "Hard blacklist protected"}

    if recommended_action == "optional_manual_only":
        # Never silently uninstall caution/gaming packages; apply reversible disable only when explicitly chosen
        d_res = adb.shell(["pm", "disable-user", "--user", "0", pkg], serial=serial)
        if "disabled" in d_res.combined.lower():
            adb.shell(["am", "force-stop", pkg], serial=serial)
            log(f"[TIER2_DISABLED] {pkg} (optional package disabled reversibly)")
            return {"package": pkg, "status": "tier2_disabled", "detail": "Reversible disable-user"}
        status = apply_tier3_choke(adb, serial, pkg, "light_choke_only", log)
        return {"package": pkg, "status": status, "detail": sanitize_error(d_res.combined)}

    if recommended_action in (
        "tier3_choke",
        "tier3_choke_plus_applinks",
        "tier3_choke_no_fgs_loop",
        "tier3_choke_plus_telemetry",
        "light_choke_only",
    ):
        status = apply_tier3_choke(adb, serial, pkg, recommended_action, log)
        return {"package": pkg, "status": status, "detail": recommended_action}

    if recommended_action == "tier2_disable_only":
        d_res = adb.shell(["pm", "disable-user", "--user", "0", pkg], serial=serial)
        if "disabled" in d_res.combined.lower():
            adb.shell(["am", "force-stop", pkg], serial=serial)
            log(f"[TIER2_DISABLED] {pkg}")
            return {"package": pkg, "status": "tier2_disabled", "detail": "Disabled for user 0"}
        err_msg = sanitize_error(d_res.combined)
        log(f"[INFO] {pkg}: {err_msg}")
        status = apply_tier3_choke(adb, serial, pkg, "tier3_choke", log)
        return {"package": pkg, "status": status, "detail": err_msg}

    if recommended_action == "tier2_disable_and_suspend":
        d_res = adb.shell(["pm", "disable-user", "--user", "0", pkg], serial=serial)
        if "disabled" in d_res.combined.lower():
            adb.shell(["pm", "suspend", "--user", "0", pkg], serial=serial)
            adb.shell(["am", "force-stop", pkg], serial=serial)
            log(f"[TIER2_DISABLED_SUSPENDED] {pkg}")
            return {"package": pkg, "status": "tier2_disabled", "detail": "Disabled + Suspended"}
        err_msg = sanitize_error(d_res.combined)
        log(f"[ESCALATE] {pkg}: {err_msg}")
        status = apply_tier3_choke(adb, serial, pkg, "tier3_choke", log)
        return {"package": pkg, "status": status, "detail": err_msg}

    # Tier 1: Uninstall for user 0 -> fallback Tier 2 -> fallback Tier 3
    u_res = adb.shell(["pm", "uninstall", "-k", "--user", "0", pkg], serial=serial)
    if "Success" in u_res.combined:
        log(f"[TIER1_UNINSTALLED] {pkg}")
        return {"package": pkg, "status": "tier1_uninstalled", "detail": "Uninstalled for user 0"}

    err_msg = sanitize_error(u_res.combined)
    log(f"[ESCALATE] {pkg}: {err_msg}")
    d_res = adb.shell(["pm", "disable-user", "--user", "0", pkg], serial=serial)
    if "disabled" in d_res.combined.lower():
        adb.shell(["pm", "suspend", "--user", "0", pkg], serial=serial)
        adb.shell(["am", "force-stop", pkg], serial=serial)
        log(f"[TIER2_DISABLED_SUSPENDED] {pkg}")
        return {"package": pkg, "status": "tier2_disabled", "detail": err_msg}

    status = apply_tier3_choke(adb, serial, pkg, "tier3_choke", log)
    return {"package": pkg, "status": status, "detail": err_msg}


def _probe_dns_works(adb: AdbClient, serial: Optional[str]) -> bool:
    """Verify domain resolution works (avoid relying solely on ICMP ping if blocked)."""
    # Try ping first; if ICMP blocked, check if `toybox` / `getaddrinfo` or `cmd connectivity` shows active net
    ping_res = adb.shell(["ping", "-c", "1", "-W", "3", "dns.google"], serial=serial, timeout=8)
    if "1 received" in ping_res.combined or "1 packets received" in ping_res.combined:
        return True
    # Fallback: `nslookup` or `curl`/http check if available; `getent` works on Android toybox
    getent_res = adb.shell(["getent", "hosts", "dns.google"], serial=serial, timeout=6)
    return getent_res.ok and bool(getent_res.stdout.strip())


def apply_os_tuning(
    adb: AdbClient,
    serial: Optional[str],
    preset: str,
    enable_private_dns: bool,
    clear_assistant: Optional[bool],
    trim_caches: bool,
    log: Callable[[str], None],
) -> dict[str, str]:
    """Apply verified non-root OS settings, freezer, and DoT-probed Private DNS."""
    cmds = [
        ["device_config", "put", "activity_manager_native_boot", "use_freezer", "true"],
        ["settings", "put", "global", "cached_apps_freezer", "enabled"],
        ["settings", "put", "global", "ble_scan_always_enabled", "0"],
        ["settings", "put", "global", "wifi_scan_always_enabled", "0"],
        ["settings", "put", "global", "send_action_app_error", "0"],
        ["settings", "put", "global", "network_improve_plan", "0"],
        ["settings", "put", "global", "nip_agree", "0"],
        ["settings", "put", "global", "window_animation_scale", "0.5"],
        ["settings", "put", "global", "transition_animation_scale", "0.5"],
        ["settings", "put", "global", "animator_duration_scale", "0.5"],
    ]
    ok_cmds = sum(1 for c in cmds if adb.shell(c, serial=serial).ok)
    log(f"[OS_TUNING] Applied {ok_cmds}/{len(cmds)} freezer, animation, and radio/telemetry flags.")

    should_clear_assistant = (preset == "aggressive_4gb") if clear_assistant is None else bool(clear_assistant)
    if should_clear_assistant:
        adb.shell(["settings", "delete", "secure", "assistant"], serial=serial)
        adb.shell(["settings", "delete", "secure", "voice_interaction_service"], serial=serial)
        log("[ASSISTANT] Cleared default assistant / voice_interaction_service.")

    dns_status = "unchanged"
    if enable_private_dns:
        mode_res = adb.shell(["settings", "get", "global", "private_dns_mode"], serial=serial)
        spec_res = adb.shell(["settings", "get", "global", "private_dns_specifier"], serial=serial)
        prev_mode = mode_res.stdout.strip() if mode_res.ok else ""
        prev_spec = spec_res.stdout.strip() if spec_res.ok else ""

        if prev_mode == "hostname" and prev_spec and prev_spec != "null":
            dns_status = f"preserved:{prev_spec}"
            log(f"[PRIVATE_DNS] Preserved existing custom Private DNS: {prev_spec}")
        else:
            adb.shell(["settings", "put", "global", "private_dns_mode", "hostname"], serial=serial)
            adb.shell(["settings", "put", "global", "private_dns_specifier", "dns.adguard-dns.com"], serial=serial)
            time.sleep(1.5)
            if _probe_dns_works(adb, serial):
                dns_status = "dns.adguard-dns.com"
                log("[PRIVATE_DNS] Active & verified: dns.adguard-dns.com")
            else:
                if prev_mode and prev_mode != "null":
                    adb.shell(["settings", "put", "global", "private_dns_mode", prev_mode], serial=serial)
                else:
                    adb.shell(["settings", "delete", "global", "private_dns_mode"], serial=serial)
                if prev_spec and prev_spec != "null":
                    adb.shell(["settings", "put", "global", "private_dns_specifier", prev_spec], serial=serial)
                else:
                    adb.shell(["settings", "delete", "global", "private_dns_specifier"], serial=serial)
                dns_status = "reverted_offline_or_blocked"
                log("[PRIVATE_DNS] Reverted (network offline or DoT port 853 unreachable).")

    if trim_caches:
        trim_res = adb.shell(["pm", "trim-caches", "128G"], serial=serial, timeout=30)
        if trim_res.ok:
            log("[CACHE_TRIM] Executed pm trim-caches 128G.")
        else:
            log(f"[WARN] Cache trim failed: {sanitize_error(trim_res.combined)}")

    return {"private_dns": dns_status}


def run_optimization(
    adb: AdbClient,
    serial: Optional[str] = None,
    preset: str = "balanced",
    selected_packages: Optional[list[str]] = None,
    choke_third_party: bool = True,
    enable_private_dns: bool = True,
    clear_assistant: Optional[bool] = None,
    trim_caches: bool = True,
    log_fn: Optional[Callable[[str], None]] = None,
) -> dict[str, Any]:
    """Validate inputs -> snapshot -> package optimization -> 3P choke -> OS tuning -> benchmark."""
    if preset not in VALID_PRESETS:
        raise ValueError(f"Invalid preset '{preset}'. Expected one of {VALID_PRESETS}.")

    log = log_fn or (lambda _msg: None)
    registry = load_registry()
    bl_data = load_blacklist()
    static_blacklist = get_hard_blacklist_set()
    pkg_index = {item["package_name"]: item for item in registry["packages"]}

    if selected_packages is not None:
        if not isinstance(selected_packages, list) or not all(isinstance(p, str) for p in selected_packages):
            raise ValueError("selected_packages must be a list of package name strings.")
        if not selected_packages:
            raise ValueError("selected_packages cannot be empty.")
        for pkg in selected_packages:
            if pkg in static_blacklist:
                raise ValueError(f"Refused: '{pkg}' is protected by the hard bootloop-prevention blacklist.")
            if pkg not in pkg_index:
                raise ValueError(f"Unknown package '{pkg}' is not in the verified registry.")
        targets = [pkg_index[p] for p in dict.fromkeys(selected_packages)]
    else:
        targets = [item for item in registry["packages"] if preset in item.get("presets", [])]

    resolved_serial = adb.verify_device_ready(serial)
    active_launcher = adb.detect_active_launcher(serial=resolved_serial)
    blacklist = get_hard_blacklist_set(active_launcher)
    if selected_packages is not None:
        for pkg in selected_packages:
            if pkg in blacklist:
                raise ValueError(f"Refused: '{pkg}' is the active launcher and cannot be modified.")

    target_names = [t["package_name"] for t in targets]
    log(f"[INIT] Device: {resolved_serial} | Launcher: {active_launcher or 'unknown'} | Preset: {preset}")

    pkg_state = adb.list_packages(serial=resolved_serial)
    enabled_set = pkg_state["enabled"]

    third_party_candidates: list[str] = []
    if choke_third_party and preset in ("balanced", "aggressive_4gb"):
        for pkg in sorted(pkg_state["third_party"] & enabled_set):
            if pkg in blacklist or is_protected_user_app(pkg, bl=bl_data):
                continue
            third_party_candidates.append(pkg)

    before_metrics = collect_diagnostics(adb, serial=resolved_serial)
    snapshot_path = create_snapshot(
        adb,
        serial=resolved_serial,
        target_packages=target_names,
        third_party_candidates=third_party_candidates,
        label=preset,
    )
    log(f"[SNAPSHOT] Saved: {snapshot_path.name}")

    outcomes: list[dict[str, str]] = []
    modified_packages: list[str] = []
    for item in targets:
        pkg = item["package_name"]
        if pkg not in pkg_state["all_known"]:
            continue
        if pkg not in enabled_set and item["safety_tier"] != "OEM_LOCKED_CHOKE_ONLY":
            continue
        outcome = neutralize_package(
            adb, resolved_serial, pkg, item["recommended_action"], blacklist, log
        )
        outcomes.append(outcome)
        if outcome["status"] != "blocked_by_safety":
            modified_packages.append(pkg)

    third_party_choked: list[str] = []
    for pkg in third_party_candidates:
        r1 = adb.shell(["cmd", "appops", "set", pkg, "RUN_IN_BACKGROUND", "ignore"], serial=resolved_serial)
        r2 = adb.shell(["cmd", "appops", "set", pkg, "RUN_ANY_IN_BACKGROUND", "ignore"], serial=resolved_serial)
        r3 = adb.shell(["cmd", "appops", "set", pkg, "WAKE_LOCK", "ignore"], serial=resolved_serial)
        adb.shell(["am", "set-standby-bucket", pkg, "rare"], serial=resolved_serial)
        if r1.ok or r2.ok or r3.ok:
            third_party_choked.append(pkg)

    if third_party_choked:
        log(f"[3P_CHOKE] Restricted background execution for {len(third_party_choked)} non-critical user apps.")

    update_snapshot_mutations(snapshot_path, modified_packages, third_party_choked)

    os_result = apply_os_tuning(
        adb,
        serial=resolved_serial,
        preset=preset,
        enable_private_dns=enable_private_dns,
        clear_assistant=clear_assistant,
        trim_caches=trim_caches,
        log=log,
    )

    after_metrics = collect_diagnostics(adb, serial=resolved_serial)
    log("[DONE] Optimization complete. Reboot recommended to lock in Cached Apps Freezer.")
    return {
        "serial": resolved_serial,
        "preset": preset,
        "snapshot": snapshot_path.name,
        "active_launcher": active_launcher,
        "outcomes": outcomes,
        "third_party_choked_count": len(third_party_choked),
        "os_result": os_result,
        "before": before_metrics,
        "after": after_metrics,
    }
