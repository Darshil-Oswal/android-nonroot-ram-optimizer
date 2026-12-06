"""Timestamped JSON snapshot capture and 1-click full state rollback."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

from .adb_engine import AdbClient, ROOT_DIR

SNAPSHOT_DIR = ROOT_DIR / "snapshots"
SNAPSHOT_NAME_RE = re.compile(r"^snapshot_[A-Za-z0-9._-]+\.json$")
STANDBY_BUCKET_MAP = {
    "5": "exempted",
    "10": "active",
    "20": "working_set",
    "30": "frequent",
    "40": "rare",
    "45": "restricted",
    "50": "never",
}

TRACKED_SETTINGS = [
    ("global", "cached_apps_freezer"),
    ("global", "ble_scan_always_enabled"),
    ("global", "wifi_scan_always_enabled"),
    ("global", "send_action_app_error"),
    ("global", "network_improve_plan"),
    ("global", "nip_agree"),
    ("global", "window_animation_scale"),
    ("global", "transition_animation_scale"),
    ("global", "animator_duration_scale"),
    ("global", "private_dns_mode"),
    ("global", "private_dns_specifier"),
    ("secure", "assistant"),
    ("secure", "voice_interaction_service"),
]


def _get_standby_bucket_name(adb: AdbClient, serial: Optional[str], pkg: str) -> str:
    res = adb.shell(["am", "get-standby-bucket", pkg], serial=serial)
    raw = res.stdout.strip() if res.ok else ""
    return STANDBY_BUCKET_MAP.get(raw, "active")


def create_snapshot(
    adb: AdbClient,
    serial: Optional[str],
    target_packages: list[str],
    third_party_candidates: Optional[list[str]] = None,
    label: str = "pre_optimize",
) -> Path:
    """Capture package states, standby buckets, settings, and device_config safely."""
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    pkg_state = adb.list_packages(serial=serial)
    if not pkg_state["enabled"]:
        raise RuntimeError("Refusing to write empty snapshot: enabled package list was empty.")

    settings_state: dict[str, dict[str, Optional[str]]] = {"global": {}, "secure": {}}
    for ns, key in TRACKED_SETTINGS:
        res = adb.shell(["settings", "get", ns, key], serial=serial)
        if not res.ok:
            # Mark None so rollback skips keys that failed to read rather than deleting them
            settings_state[ns][key] = None
        else:
            settings_state[ns][key] = res.stdout.strip()

    freezer_res = adb.shell(
        ["device_config", "get", "activity_manager_native_boot", "use_freezer"],
        serial=serial,
    )
    use_freezer_cfg: Optional[str] = freezer_res.stdout.strip() if freezer_res.ok else None

    choked_all = list(dict.fromkeys([*target_packages, *(third_party_candidates or [])]))
    pre_buckets: dict[str, str] = {}
    for pkg in choked_all:
        if pkg in pkg_state["all_known"]:
            pre_buckets[pkg] = _get_standby_bucket_name(adb, serial, pkg)

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    safe_serial = re.sub(r"[^A-Za-z0-9._-]", "_", serial or "default")
    path = SNAPSHOT_DIR / f"snapshot_{safe_serial}_{ts}.json"

    payload: dict[str, Any] = {
        "schema_version": "1.1.0",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "label": label,
        "serial": serial,
        "enabled_packages": sorted(pkg_state["enabled"]),
        "disabled_packages": sorted(pkg_state["disabled"]),
        "uninstalled_packages": sorted(pkg_state["uninstalled"]),
        "target_packages": target_packages,
        "modified_packages": [],
        "third_party_choked": list(third_party_candidates or []),
        "pre_buckets": pre_buckets,
        "settings": settings_state,
        "device_config": {
            "activity_manager_native_boot.use_freezer": use_freezer_cfg,
        },
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def update_snapshot_mutations(
    snapshot_path: Path,
    modified_packages: list[str],
    third_party_choked: list[str],
) -> None:
    """Record exact mutated package lists into the snapshot for precise rollback."""
    data = json.loads(snapshot_path.read_text(encoding="utf-8"))
    data["modified_packages"] = modified_packages
    data["third_party_choked"] = third_party_choked
    snapshot_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def list_snapshots() -> list[dict[str, str]]:
    if not SNAPSHOT_DIR.exists():
        return []
    items: list[dict[str, str]] = []
    for path in sorted(SNAPSHOT_DIR.glob("snapshot_*.json"), reverse=True):
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
            items.append(
                {
                    "filename": path.name,
                    "created_at_utc": str(meta.get("created_at_utc", "")),
                    "label": str(meta.get("label", "")),
                    "serial": str(meta.get("serial") or ""),
                }
            )
        except (OSError, json.JSONDecodeError):
            continue
    return items


def _resolve_snapshot_path(filename: str) -> Path:
    if not SNAPSHOT_NAME_RE.match(filename):
        raise FileNotFoundError(f"Invalid snapshot filename: {filename}")
    path = (SNAPSHOT_DIR / filename).resolve()
    if not path.is_relative_to(SNAPSHOT_DIR.resolve()) or not path.is_file():
        raise FileNotFoundError(f"Snapshot not found: {filename}")
    return path


def restore_snapshot(
    adb: AdbClient,
    filename: str,
    serial: Optional[str] = None,
    log_fn: Optional[Callable[[str], None]] = None,
) -> dict[str, int]:
    """Restore packages, AppOps, app-links, standby buckets, and settings from a snapshot."""
    log = log_fn or (lambda _msg: None)
    path = _resolve_snapshot_path(filename)
    adb.verify_device_ready(serial)

    snap = json.loads(path.read_text(encoding="utf-8"))
    was_enabled = set(snap.get("enabled_packages", []))
    was_disabled = set(snap.get("disabled_packages", []))
    current = adb.list_packages(serial=serial)

    reinstalled = 0
    reenabled = 0
    reset_ops = 0

    for pkg in sorted(was_enabled - current["enabled"]):
        if pkg in current["disabled"]:
            adb.shell(["pm", "unsuspend", "--user", "0", pkg], serial=serial)
            res_enable = adb.shell(["pm", "enable", pkg], serial=serial)
            if res_enable.ok and "enabled" in res_enable.combined.lower():
                reenabled += 1
                log(f"[RESTORE] Re-enabled {pkg}")
        else:
            res = adb.shell(["cmd", "package", "install-existing", pkg], serial=serial)
            if res.ok and "installed" in res.combined.lower():
                reinstalled += 1
                log(f"[RESTORE] Re-installed {pkg}")

    for pkg in sorted(was_disabled - current["disabled"]):
        if pkg in current["all_known"]:
            adb.shell(["pm", "disable-user", "--user", "0", pkg], serial=serial)

    # Restore AppOps, app-links, and standby buckets for actually mutated OEM + 3P packages
    mutated = snap.get("modified_packages")
    if mutated is None or mutated == []:
        mutated = [p for p in snap.get("target_packages", []) if p in current["all_known"]]
    to_reset = list(dict.fromkeys([*mutated, *snap.get("third_party_choked", [])]))
    pre_buckets: dict[str, str] = snap.get("pre_buckets", {})

    for pkg in to_reset:
        adb.shell(["cmd", "appops", "reset", pkg], serial=serial)
        adb.shell(["pm", "set-app-links-allowed", "--user", "0", "--package", pkg, "true"], serial=serial)
        prev_bucket = pre_buckets.get(pkg, "active")
        adb.shell(["am", "set-standby-bucket", pkg, prev_bucket], serial=serial)
        reset_ops += 1

    for ns, entries in snap.get("settings", {}).items():
        for key, val in entries.items():
            if val is None:
                continue
            if val == "null" or val == "":
                adb.shell(["settings", "delete", ns, key], serial=serial)
            else:
                adb.shell_quoted(["settings", "put", ns, key, str(val)], serial=serial)

    cfg_freezer = snap.get("device_config", {}).get("activity_manager_native_boot.use_freezer")
    if cfg_freezer is not None:
        if cfg_freezer == "" or cfg_freezer == "null":
            adb.shell(["device_config", "delete", "activity_manager_native_boot", "use_freezer"], serial=serial)
        else:
            adb.shell_quoted(
                ["device_config", "put", "activity_manager_native_boot", "use_freezer", str(cfg_freezer)],
                serial=serial,
            )

    log(f"[RESTORE] Complete: reinstalled={reinstalled}, reenabled={reenabled}, appops_reset={reset_ops}")
    return {"reinstalled": reinstalled, "reenabled": reenabled, "appops_reset": reset_ops}
