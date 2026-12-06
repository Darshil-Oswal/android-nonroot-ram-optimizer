"""Comprehensive unit tests for safety, rollback, server security, diagnostics, and script parity."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

from backend.adb_engine import AdbClient, AdbResult, sanitize_error
from backend.diagnostics import parse_freezer_state, parse_free_m, parse_meminfo
from backend.optimizer import (
    apply_os_tuning,
    get_hard_blacklist_set,
    is_protected_user_app,
    neutralize_package,
    run_optimization,
)
from backend.rollback import create_snapshot, restore_snapshot
from backend.server import CSRF_TOKEN, OptimizerHandler
from backend.shizuku_export import generate_shizuku_sh, generate_windows_ps1


class FakeAdb:
    """Deterministic fake ADB client supporting custom response hooks."""

    def __init__(self, responses: dict[tuple[str, ...], AdbResult] | None = None) -> None:
        self.responses = responses or {}
        self.calls: list[list[str]] = []

    def run(self, args: list[str], serial=None, timeout=20) -> AdbResult:
        self.calls.append(args)
        return self.responses.get(tuple(args), AdbResult(0, "Success", ""))

    def shell(self, args: list[str] | str, serial=None, timeout=20) -> AdbResult:
        cmd = args if isinstance(args, list) else args.split()
        self.calls.append(cmd)
        return self.responses.get(tuple(cmd), AdbResult(0, "Success", ""))

    def shell_quoted(self, args: list[str], serial=None, timeout=20) -> AdbResult:
        self.calls.append(args)
        return self.responses.get(tuple(args), AdbResult(0, "Success", ""))

    def verify_device_ready(self, serial=None) -> str:
        return serial or "FAKE_SERIAL"

    def detect_active_launcher(self, serial=None) -> str:
        return "com.android.launcher3"

    def list_packages(self, serial=None) -> dict[str, set[str]]:
        return {
            "enabled": {"com.android.launcher3", "com.vivo.browser", "com.vivo.appstore", "com.flipkart.android", "com.whatsapp"},
            "disabled": {"com.vivo.magazine"},
            "uninstalled": set(),
            "third_party": {"com.flipkart.android", "com.whatsapp"},
            "all_known": {"com.android.launcher3", "com.vivo.browser", "com.vivo.appstore", "com.vivo.magazine", "com.flipkart.android", "com.whatsapp"},
        }


class OptimizerTests(unittest.TestCase):
    def test_hard_blacklist_blocks_critical_and_active_launcher(self) -> None:
        bl = get_hard_blacklist_set(active_launcher="com.android.launcher3")
        self.assertIn("com.android.launcher3", bl)
        self.assertIn("com.vivo.sps", bl)
        self.assertIn("com.google.android.gms", bl)

        fake = FakeAdb()
        res = neutralize_package(fake, None, "com.vivo.sps", "pm_uninstall_user_0", bl, lambda _: None)  # type: ignore[arg-type]
        self.assertEqual(res["status"], "blocked_by_safety")
        self.assertEqual(fake.calls, [])

    def test_optional_manual_only_never_runs_pm_uninstall(self) -> None:
        fake = FakeAdb({("pm", "disable-user", "--user", "0", "com.vivo.gamecube"): AdbResult(0, "new state: disabled-user", "")})
        res = neutralize_package(fake, None, "com.vivo.gamecube", "optional_manual_only", set(), lambda _: None)  # type: ignore[arg-type]
        self.assertEqual(res["status"], "tier2_disabled")
        self.assertFalse(any(c[:2] == ["pm", "uninstall"] for c in fake.calls))

    def test_protected_user_apps_never_restricted(self) -> None:
        for pkg in (
            "com.whatsapp",
            "moe.shizuku.privileged.api",
            "com.google.android.apps.nbu.paisa.user",
            "com.phonepe.app",
            "net.one97.paytm",
            "in.org.npci.upiapp",
            "com.digilocker.android",
            "com.sbi.lotusintouch",
            "com.cloudflare.onedotonedotonedotone",
            "com.azure.authenticator",
            "com.x8bit.bitwarden",
            "com.spotify.music",
        ):
            self.assertTrue(is_protected_user_app(pkg), f"Expected protected: {pkg}")

        self.assertFalse(is_protected_user_app("com.flipkart.android"))
        self.assertFalse(is_protected_user_app("in.swiggy.android"))

    def test_tier2_and_tier3_escalations(self) -> None:
        pkg = "com.vivo.magazine"
        fake = FakeAdb(
            {
                ("pm", "uninstall", "-k", "--user", "0", pkg): AdbResult(1, "Failure [DELETE_FAILED_INTERNAL_ERROR]", ""),
                ("pm", "disable-user", "--user", "0", pkg): AdbResult(0, f"Package {pkg} new state: disabled-user", ""),
            }
        )
        res = neutralize_package(fake, None, pkg, "pm_uninstall_user_0", set(), lambda _: None)  # type: ignore[arg-type]
        self.assertEqual(res["status"], "tier2_disabled")
        self.assertIn(["pm", "suspend", "--user", "0", pkg], fake.calls)

        pkg2 = "com.vivo.appstore"
        fake2 = FakeAdb(
            {
                ("pm", "uninstall", "-k", "--user", "0", pkg2): AdbResult(1, "Failure [DELETE_FAILED_USER_RESTRICTED]", ""),
                ("pm", "disable-user", "--user", "0", pkg2): AdbResult(255, "", f"SecurityException: Cannot disable {pkg2}"),
            }
        )
        res2 = neutralize_package(fake2, None, pkg2, "pm_uninstall_user_0", set(), lambda _: None)  # type: ignore[arg-type]
        self.assertEqual(res2["status"], "tier3_choked")
        self.assertIn(["cmd", "appops", "set", pkg2, "RUN_ANY_IN_BACKGROUND", "ignore"], fake2.calls)
        self.assertIn(["am", "force-stop", pkg2], fake2.calls)

    def test_run_optimization_validation_and_snapshot_rollback(self) -> None:
        fake = FakeAdb(
            {
                ("am", "get-standby-bucket", "com.flipkart.android"): AdbResult(0, "10", ""),
                ("settings", "get", "global", "private_dns_mode"): AdbResult(0, "opportunistic", ""),
                ("settings", "get", "global", "private_dns_specifier"): AdbResult(0, "null", ""),
                ("ping", "-c", "1", "-W", "3", "dns.google"): AdbResult(0, "1 received", ""),
                ("free", "-m"): AdbResult(0, "Mem: 3466 3000 466 0 0\nSwap: 2047 900 1147\n", ""),
                ("dumpsys", "meminfo"): AdbResult(0, "Total RAM: 3,549,832K\n Free RAM: 1,000,000K\n", ""),
                ("dumpsys", "activity", "settings"): AdbResult(0, "use_freezer=true\n", ""),
                ("dumpsys", "activity", "oom"): AdbResult(0, "Apps frozen: 2\n", ""),
            }
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("backend.rollback.SNAPSHOT_DIR", Path(tmpdir)):
                with self.assertRaises(ValueError):
                    run_optimization(fake, selected_packages=["com.vivo.sps"])  # type: ignore[arg-type]
                with self.assertRaises(ValueError):
                    run_optimization(fake, selected_packages=[])  # type: ignore[arg-type]
                with self.assertRaises(ValueError):
                    run_optimization(fake, preset="invalid_preset")  # type: ignore[arg-type]

                out = run_optimization(fake, preset="balanced", clear_assistant=False)  # type: ignore[arg-type]
                snap_file = out["snapshot"]
                snap_data = json.loads((Path(tmpdir) / snap_file).read_text(encoding="utf-8"))
                self.assertIn("com.flipkart.android", snap_data["third_party_choked"])
                self.assertNotIn("com.whatsapp", snap_data["third_party_choked"])
                self.assertEqual(snap_data["pre_buckets"]["com.flipkart.android"], "active")
                self.assertFalse(any(c[:3] == ["settings", "delete", "secure"] for c in fake.calls))

                # Traversal must fail
                with self.assertRaises(FileNotFoundError):
                    restore_snapshot(fake, "../evil.json")  # type: ignore[arg-type]

                fake.calls.clear()
                res = restore_snapshot(fake, snap_file)  # type: ignore[arg-type]
                self.assertGreaterEqual(res["appops_reset"], 1)
                self.assertIn(["cmd", "appops", "reset", "com.flipkart.android"], fake.calls)
                self.assertIn(["am", "set-standby-bucket", "com.flipkart.android", "active"], fake.calls)

    def test_private_dns_preserves_custom_and_reverts_when_blocked(self) -> None:
        # 1. Preserve custom hostname
        fake_custom = FakeAdb(
            {
                ("settings", "get", "global", "private_dns_mode"): AdbResult(0, "hostname", ""),
                ("settings", "get", "global", "private_dns_specifier"): AdbResult(0, "my.nextdns.io", ""),
            }
        )
        res1 = apply_os_tuning(fake_custom, None, "balanced", True, False, False, lambda _: None)  # type: ignore[arg-type]
        self.assertEqual(res1["private_dns"], "preserved:my.nextdns.io")

        # 2. Revert to deleted state when previously unset and DoT probe fails
        fake_fail = FakeAdb(
            {
                ("settings", "get", "global", "private_dns_mode"): AdbResult(0, "null", ""),
                ("settings", "get", "global", "private_dns_specifier"): AdbResult(0, "null", ""),
                ("ping", "-c", "1", "-W", "3", "dns.google"): AdbResult(1, "", "unreachable"),
                ("getent", "hosts", "dns.google"): AdbResult(2, "", ""),
            }
        )
        res2 = apply_os_tuning(fake_fail, None, "balanced", True, False, False, lambda _: None)  # type: ignore[arg-type]
        self.assertEqual(res2["private_dns"], "reverted_offline_or_blocked")
        self.assertIn(["settings", "delete", "global", "private_dns_mode"], fake_fail.calls)

    def test_create_snapshot_refuses_empty_packages(self) -> None:
        class EmptyAdb(FakeAdb):
            def list_packages(self, serial=None):
                return {"enabled": set(), "disabled": set(), "uninstalled": set(), "third_party": set(), "all_known": set()}

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("backend.rollback.SNAPSHOT_DIR", Path(tmpdir)):
                with self.assertRaises(RuntimeError):
                    create_snapshot(EmptyAdb(), "SER123", ["com.vivo.browser"])  # type: ignore[arg-type]

    def test_sanitize_error_and_diagnostics_parsers(self) -> None:
        raw = "Exception occurred\njava.lang.SecurityException: Cannot disable foo\n\tat com.android.server.pm..."
        msg = sanitize_error(raw)
        self.assertNotIn("at com.android.server", msg)
        self.assertIn("OEM permission guard", msg)

        # Malformed / localized free -m should not crash
        f = parse_free_m("  Mem: 3466 3340 126 5 1\n  Swap: bad line\n")
        self.assertEqual(f["linux_free_mb"], 126)
        self.assertEqual(f["swap_used_mb"], 0)

        mem_out = """
Total RSS by process:
    355.612K: system (pid 2600)
    115,828K: com.whatsapp (pid 7840)

Total RAM: 3,549,832K (status normal)
 Free RAM: 1,063,609K (  351,929K cached pss +   651,580K cached kernel +    60,100K free)
 Used RAM: 3,021,942K (2,169,042K used pss +   852,900K kernel)
"""
        m = parse_meminfo(mem_out)
        self.assertAlmostEqual(m["free_ram_mb"], 1038.7, places=1)
        self.assertIsNone(m["zram_physical_mb"])
        self.assertEqual(len(m["top_processes"]), 2)
        self.assertTrue(parse_freezer_state("use_freezer=true\nApps frozen: 4\n")["use_freezer"])

    def test_script_exports_and_checked_in_files_in_sync(self) -> None:
        root = Path(__file__).resolve().parent.parent
        sh_bal = generate_shizuku_sh("balanced")
        sh_agg = generate_shizuku_sh("aggressive_4gb")
        ps1_bal = generate_windows_ps1("balanced")

        for txt in (sh_bal, sh_agg, ps1_bal):
            self.assertNotIn("BOOT_COMPLETED", txt)
            self.assertNotIn("com.vivo.sps", txt)
        self.assertIn("is_present", sh_bal)
        self.assertIn("SYSTEM_ALERT_WINDOW", sh_bal)
        self.assertIn("settings delete secure assistant", sh_agg)

        # Verify checked-in scripts match generator output and .sh files are LF-only
        self.assertEqual((root / "scripts" / "vivo_iqoo_shizuku_balanced.sh").read_text(encoding="utf-8"), sh_bal)
        self.assertEqual((root / "scripts" / "vivo_iqoo_shizuku_aggressive_4gb.sh").read_text(encoding="utf-8"), sh_agg)
        self.assertEqual((root / "scripts" / "vivo_iqoo_adb_optimizer.ps1").read_text(encoding="utf-8"), ps1_bal)
        self.assertNotIn(b"\r\n", (root / "scripts" / "vivo_iqoo_shizuku_balanced.sh").read_bytes())
        self.assertNotIn(b"\r\n", (root / "scripts" / "vivo_iqoo_shizuku_aggressive_4gb.sh").read_bytes())

    def test_server_csrf_host_and_validation(self) -> None:
        import io
        from email.message import Message

        def invoke(method: str, path: str, body: bytes = b"", headers: dict[str, str] | None = None) -> tuple[int, bytes]:
            hdrs = Message()
            hdrs["Host"] = "127.0.0.1:8765"
            if body:
                hdrs["Content-Length"] = str(len(body))
            for k, v in (headers or {}).items():
                if k in hdrs:
                    del hdrs[k]
                hdrs[k] = v

            class DummyHandler(OptimizerHandler):
                def __init__(self) -> None:
                    self.command = method
                    self.path = path
                    self.headers = hdrs
                    self.rfile = io.BytesIO(body)
                    self.wfile = io.BytesIO()
                    self.request_version = "HTTP/1.1"
                    self.close_connection = False
                    self._status = 200

                def send_response(self, code, message=None):
                    self._status = int(code)

                def send_header(self, keyword, value):
                    return

                def end_headers(self):
                    return

            h = DummyHandler()
            if method == "POST":
                h.do_POST()
            else:
                h.do_GET()
            return h._status, h.wfile.getvalue()

        # 1. Host header DNS-rebinding blocked -> 403
        st0, _ = invoke("GET", "/api/health", headers={"Host": "evil.com:8765"})
        self.assertEqual(st0, 403)

        # 2. POST without CSRF token -> 403
        st1, _ = invoke("POST", "/api/reboot", b"{}", {"Content-Type": "application/json"})
        self.assertEqual(st1, 403)

        # 3. Invalid export preset -> 400
        st2, _ = invoke("GET", "/api/export/shizuku?preset=evil%22&format=sh")
        self.assertEqual(st2, 400)

        # 4. Path traversal -> 404
        st_trav, _ = invoke("GET", "/../AGENTS.md")
        self.assertEqual(st_trav, 404)

        # 5. Malformed JSON with valid CSRF -> 400
        st3, _ = invoke("POST", "/api/optimize", b"{bad", {"Content-Type": "application/json", "X-CSRF-Token": CSRF_TOKEN})
        self.assertEqual(st3, 400)

        # 6. Blacklisted package rejected -> 400
        st4, raw4 = invoke(
            "POST",
            "/api/optimize",
            json.dumps({"selected_packages": ["com.vivo.sps"]}).encode("utf-8"),
            {"Content-Type": "application/json", "X-CSRF-Token": CSRF_TOKEN},
        )
        self.assertEqual(st4, 400)
        self.assertIn(b"blacklist", raw4.lower())


if __name__ == "__main__":
    unittest.main()
