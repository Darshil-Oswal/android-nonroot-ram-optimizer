"""Cross-platform ADB wrapper with clean error sanitization and dynamic device probing."""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

ROOT_DIR = Path(__file__).resolve().parent.parent


def find_adb_binary() -> str:
    """Locate bundled platform-tools adb or fall back to PATH."""
    candidates = [
        ROOT_DIR / "platform-tools" / ("adb.exe" if os.name == "nt" else "adb"),
        ROOT_DIR / "bin" / ("adb.exe" if os.name == "nt" else "adb"),
    ]
    for path in candidates:
        if path.is_file():
            return str(path)
    which = shutil.which("adb")
    return which or "adb"


def sanitize_error(raw: str) -> str:
    """Strip raw Java stack traces into concise, user-safe OEM restriction summaries."""
    text = (raw or "").strip()
    if not text:
        return "Unknown ADB error"
    if "DELETE_FAILED_USER_RESTRICTED" in text:
        return "OEM locked package (DELETE_FAILED_USER_RESTRICTED); escalated to Tier-3 choke."
    if "DELETE_FAILED_INTERNAL_ERROR" in text:
        return "OEM blocked uninstall (DELETE_FAILED_INTERNAL_ERROR); escalated to Tier-2 disable/suspend."
    if "SecurityException" in text:
        first_line = next(
            (line.strip() for line in text.splitlines() if "SecurityException" in line),
            "SecurityException",
        )
        first_line = re.sub(r"^.*SecurityException:\s*", "", first_line)
        return f"OEM permission guard ({first_line}); escalated safely."
    if "no devices/emulators found" in text.lower():
        return "No authorized Android device detected over ADB."
    if "more than one device" in text.lower():
        return "Multiple ADB devices connected. Select a specific device serial."
    if "unauthorized" in text.lower():
        return "Device unauthorized. Tap 'Allow USB debugging' on your phone."
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("at ") and not stripped.startswith("Exception occurred"):
            return stripped[:180]
    return text[:180]


@dataclass
class AdbResult:
    returncode: int
    stdout: str
    stderr: str

    @property
    def combined(self) -> str:
        return "\n".join(part for part in (self.stdout, self.stderr) if part).strip()

    @property
    def ok(self) -> bool:
        return self.returncode == 0


class AdbClient:
    """Thin, safe subprocess wrapper around official Android Platform Tools adb."""

    def __init__(self, adb_path: Optional[str] = None) -> None:
        self.adb_path = adb_path or find_adb_binary()

    def run(self, args: list[str], serial: Optional[str] = None, timeout: int = 20) -> AdbResult:
        cmd = [self.adb_path]
        if serial:
            cmd.extend(["-s", serial])
        cmd.extend(args)
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
            return AdbResult(proc.returncode, proc.stdout.strip(), proc.stderr.strip())
        except FileNotFoundError:
            return AdbResult(127, "", "ADB binary not found on PATH or in platform-tools/.")
        except subprocess.TimeoutExpired:
            return AdbResult(124, "", f"ADB command timed out after {timeout}s.")

    def shell(self, shell_args: list[str] | str, serial: Optional[str] = None, timeout: int = 20) -> AdbResult:
        if isinstance(shell_args, str):
            return self.run(["shell", shell_args], serial=serial, timeout=timeout)
        return self.run(["shell", *shell_args], serial=serial, timeout=timeout)

    def shell_quoted(self, args: list[str], serial: Optional[str] = None, timeout: int = 20) -> AdbResult:
        """Execute shell arguments safely quoted for Android /system/bin/sh."""
        quoted = " ".join(shlex.quote(a) for a in args)
        return self.run(["shell", quoted], serial=serial, timeout=timeout)

    def list_devices(self) -> list[dict[str, str]]:
        res = self.run(["devices", "-l"], timeout=10)
        devices: list[dict[str, str]] = []
        if not res.ok:
            return devices
        for line in res.stdout.splitlines()[1:]:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            serial = parts[0]
            state = parts[1] if len(parts) > 1 else "unknown"
            meta = {}
            for token in parts[2:]:
                if ":" in token:
                    k, v = token.split(":", 1)
                    meta[k] = v
            devices.append(
                {
                    "serial": serial,
                    "state": state,
                    "model": meta.get("model", "Unknown"),
                    "product": meta.get("product", ""),
                    "device": meta.get("device", ""),
                }
            )
        return devices

    def verify_device_ready(self, serial: Optional[str] = None) -> str:
        """Ensure a single authorized ADB target serial is ready before mutations."""
        devices = self.list_devices()
        ready = [d for d in devices if d["state"] == "device"]
        if serial:
            if not any(d["serial"] == serial for d in ready):
                raise RuntimeError(f"Requested ADB device '{serial}' is not connected or not authorized.")
            return serial
        if not ready:
            if any(d["state"] == "unauthorized" for d in devices):
                raise RuntimeError("Device unauthorized. Tap 'Allow USB debugging' on your phone.")
            raise RuntimeError("No authorized Android device connected via ADB.")
        if len(ready) > 1:
            raise RuntimeError("Multiple ADB devices connected. Please select one device in the dashboard.")
        return ready[0]["serial"]

    def detect_active_launcher(self, serial: Optional[str] = None) -> Optional[str]:
        res = self.shell(["cmd", "shortcut", "get-default-launcher"], serial=serial)
        match = re.search(r"ComponentInfo\{([^/]+)/", res.combined)
        return match.group(1) if match else None

    def get_device_profile(self, serial: Optional[str] = None) -> dict[str, str | None]:
        def prop(name: str) -> str:
            res = self.shell(["getprop", name], serial=serial)
            return res.stdout.strip() if res.ok else ""

        def setting(ns: str, key: str) -> str:
            res = self.shell(["settings", "get", ns, key], serial=serial)
            if not res.ok:
                return ""
            val = res.stdout.strip()
            return "" if val == "null" else val

        return {
            "serial": serial,
            "brand": prop("ro.product.brand"),
            "model": prop("ro.product.model"),
            "android_version": prop("ro.build.version.release"),
            "os_display": prop("ro.vivo.os.build.display.id") or prop("ro.build.display.id"),
            "active_launcher": self.detect_active_launcher(serial),
            "private_dns_mode": setting("global", "private_dns_mode"),
            "private_dns_specifier": setting("global", "private_dns_specifier"),
            "development_settings_enabled": setting("global", "development_settings_enabled"),
        }

    def list_packages(self, serial: Optional[str] = None) -> dict[str, set[str]]:
        def _fetch(flag: str) -> set[str]:
            res = self.shell(["pm", "list", "packages", flag], serial=serial, timeout=25)
            if not res.ok:
                raise RuntimeError(f"Failed to list packages ({flag}): {sanitize_error(res.combined)}")
            pkgs: set[str] = set()
            for line in res.stdout.splitlines():
                line = line.strip()
                if line.startswith("package:"):
                    pkgs.add(line.split(":", 1)[1].strip())
            return pkgs

        enabled = _fetch("-e")
        disabled = _fetch("-d")
        all_known = _fetch("-u")
        third_party = _fetch("-3")
        uninstalled = all_known - enabled - disabled
        return {
            "enabled": enabled,
            "disabled": disabled,
            "uninstalled": uninstalled,
            "third_party": third_party,
            "all_known": all_known,
        }
