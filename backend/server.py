"""Zero-dependency local HTTP + SSE server with CSRF, Host, and Concurrency protection."""

from __future__ import annotations

import json
import mimetypes
import queue
import secrets
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .adb_engine import AdbClient, ROOT_DIR, sanitize_error
from .diagnostics import collect_diagnostics
from .optimizer import (
    VALID_PRESETS,
    get_hard_blacklist_set,
    load_blacklist,
    load_registry,
    run_optimization,
)
from .rollback import list_snapshots, restore_snapshot
from .shizuku_export import generate_shizuku_sh, generate_windows_ps1

FRONTEND_DIR = ROOT_DIR / "frontend"
MAX_BODY_BYTES = 1_048_576
CSRF_TOKEN = secrets.token_urlsafe(32)
OP_LOCK = threading.Lock()


class LogBroker:
    """Thread-safe pub-sub queue for Server-Sent Events log streaming."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: list[queue.Queue[str]] = []

    def publish(self, line: str) -> None:
        with self._lock:
            for q in list(self._subscribers):
                try:
                    q.put_nowait(line)
                except queue.Full:
                    pass

    def subscribe(self) -> queue.Queue[str]:
        q: queue.Queue[str] = queue.Queue(maxsize=256)
        with self._lock:
            self._subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue[str]) -> None:
        with self._lock:
            if q in self._subscribers:
                self._subscribers.remove(q)


BROKER = LogBroker()
ADB = AdbClient()


class OptimizerHandler(BaseHTTPRequestHandler):
    """Handles REST JSON APIs, SSE log stream, and static dashboard assets."""

    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _is_valid_host(self) -> bool:
        hosts = self.headers.get_all("Host") or []
        if len(hosts) != 1:
            return False
        host = hosts[0].strip().lower()
        hostname = host.split(":", 1)[0]
        return hostname in ("127.0.0.1", "localhost")

    def _is_valid_origin(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        parsed = urlparse(origin)
        return parsed.scheme == "http" and (parsed.hostname or "").lower() in ("127.0.0.1", "localhost")

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_text(
        self, text: str, content_type: str = "text/plain; charset=utf-8", filename: str | None = None
    ) -> None:
        body = text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        raw_len = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_len)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc
        if length < 0 or length > MAX_BODY_BYTES:
            raise ValueError("Request body size out of bounds.")
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Malformed UTF-8 or JSON request body.") from exc
        if not isinstance(parsed, dict):
            raise ValueError("JSON request body must be an object.")
        return parsed

    def do_GET(self) -> None:  # noqa: N802
        if not self._is_valid_host():
            return self._send_json({"error": "Forbidden Host header"}, status=HTTPStatus.FORBIDDEN)

        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)
        serial = qs.get("serial", [None])[0]

        if path == "/api/health":
            return self._send_json({"ok": True})

        if path == "/api/devices":
            return self._send_json({"devices": ADB.list_devices()})

        if path == "/api/state":
            all_devices = ADB.list_devices()
            ready_devices = [d for d in all_devices if d["state"] == "device"]
            if serial:
                if not any(d["serial"] == serial for d in ready_devices):
                    return self._send_json(
                        {"connected": False, "devices": ready_devices, "error": f"Device '{serial}' not ready."},
                        status=HTTPStatus.NOT_FOUND,
                    )
                target_serial = serial
            else:
                target_serial = ready_devices[0]["serial"] if ready_devices else None

            if not target_serial:
                return self._send_json(
                    {"connected": False, "devices": all_devices, "csrf_token": CSRF_TOKEN}
                )

            try:
                profile = ADB.get_device_profile(target_serial)
                diag = collect_diagnostics(ADB, target_serial)
                pkgs = ADB.list_packages(target_serial)
            except RuntimeError as exc:
                return self._send_json(
                    {"connected": False, "devices": all_devices, "error": str(exc), "csrf_token": CSRF_TOKEN},
                    status=HTTPStatus.BAD_GATEWAY,
                )

            reg = load_registry()
            bl = get_hard_blacklist_set(profile.get("active_launcher"))
            enriched = []
            for item in reg["packages"]:
                name = item["package_name"]
                if name in pkgs["enabled"]:
                    state = "enabled"
                elif name in pkgs["disabled"]:
                    state = "disabled"
                elif name in pkgs["all_known"]:
                    state = "uninstalled"
                else:
                    state = "not_present"
                enriched.append({**item, "device_state": state, "blacklisted": name in bl})

            return self._send_json(
                {
                    "connected": True,
                    "csrf_token": CSRF_TOKEN,
                    "devices": ready_devices,
                    "profile": profile,
                    "diagnostics": diag,
                    "packages": enriched,
                    "snapshots": list_snapshots(),
                    "blacklist": load_blacklist(),
                }
            )

        if path == "/api/registry":
            return self._send_json({"registry": load_registry(), "blacklist": load_blacklist()})

        if path == "/api/snapshots":
            return self._send_json({"snapshots": list_snapshots()})

        if path == "/api/export/shizuku":
            preset = qs.get("preset", ["balanced"])[0]
            fmt = qs.get("format", ["sh"])[0]
            if preset not in VALID_PRESETS:
                return self._send_json({"error": "Invalid preset"}, status=HTTPStatus.BAD_REQUEST)
            if fmt not in ("sh", "ps1"):
                return self._send_json({"error": "Invalid format"}, status=HTTPStatus.BAD_REQUEST)
            if fmt == "ps1":
                return self._send_text(
                    generate_windows_ps1(preset),  # type: ignore[arg-type]
                    filename=f"vivo_iqoo_adb_{preset}.ps1",
                )
            return self._send_text(
                generate_shizuku_sh(preset),  # type: ignore[arg-type]
                filename=f"vivo_iqoo_shizuku_{preset}.sh",
            )

        if path == "/api/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            q = BROKER.subscribe()
            try:
                self.wfile.write(b"data: [CONNECTED] Live log stream ready.\n\n")
                self.wfile.flush()
                while True:
                    try:
                        msg = q.get(timeout=15)
                        for subline in str(msg).splitlines() or [""]:
                            self.wfile.write(f"data: {subline}\n".encode("utf-8"))
                        self.wfile.write(b"\n")
                        self.wfile.flush()
                    except queue.Empty:
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                self.close_connection = True
                BROKER.unsubscribe(q)
            return

        # Serve static frontend files cleanly with path traversal guard
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        base_dir = FRONTEND_DIR.resolve()
        file_path = (base_dir / rel).resolve()
        if not file_path.is_relative_to(base_dir) or not file_path.is_file():
            return self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

        ctype, _ = mimetypes.guess_type(str(file_path))
        data = file_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{ctype or 'application/octet-stream'}")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # noqa: N802
        if not self._is_valid_host() or not self._is_valid_origin():
            return self._send_json({"error": "Forbidden cross-origin or host request"}, status=HTTPStatus.FORBIDDEN)

        ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        if ctype != "application/json":
            return self._send_json({"error": "Content-Type must be application/json"}, status=HTTPStatus.UNSUPPORTED_MEDIA_TYPE)

        token = self.headers.get("X-CSRF-Token", "")
        if not secrets.compare_digest(token, CSRF_TOKEN):
            return self._send_json({"error": "Invalid or missing X-CSRF-Token"}, status=HTTPStatus.FORBIDDEN)

        path = urlparse(self.path).path
        try:
            body = self._read_json()
        except ValueError as exc:
            return self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)

        serial = body.get("serial")
        if serial is not None and not isinstance(serial, str):
            return self._send_json({"error": "serial must be a string"}, status=HTTPStatus.BAD_REQUEST)

        if not OP_LOCK.acquire(blocking=False):
            return self._send_json(
                {"error": "Another ADB operation is currently running. Please wait."},
                status=HTTPStatus.CONFLICT,
            )

        try:
            if path == "/api/optimize":
                try:
                    clear_assist = body.get("clear_assistant")
                    result = run_optimization(
                        ADB,
                        serial=serial,
                        preset=str(body.get("preset", "balanced")),
                        selected_packages=body.get("selected_packages"),
                        choke_third_party=bool(body.get("choke_third_party", True)),
                        enable_private_dns=bool(body.get("enable_private_dns", True)),
                        clear_assistant=None if clear_assist is None else bool(clear_assist),
                        trim_caches=bool(body.get("trim_caches", True)),
                        log_fn=BROKER.publish,
                    )
                    return self._send_json(result)
                except ValueError as exc:
                    return self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
                except RuntimeError as exc:
                    return self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_GATEWAY)

            if path == "/api/rollback":
                filename = str(body.get("filename", ""))
                try:
                    res = restore_snapshot(ADB, filename, serial=serial, log_fn=BROKER.publish)
                    return self._send_json({"ok": True, "result": res})
                except FileNotFoundError as exc:
                    return self._send_json({"error": str(exc)}, status=HTTPStatus.NOT_FOUND)
                except RuntimeError as exc:
                    return self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_GATEWAY)

            if path == "/api/reboot":
                try:
                    target_serial = ADB.verify_device_ready(serial)
                except RuntimeError as exc:
                    return self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_GATEWAY)
                res = ADB.run(["reboot"], serial=target_serial, timeout=10)
                if not res.ok:
                    return self._send_json(
                        {"error": sanitize_error(res.combined)}, status=HTTPStatus.BAD_GATEWAY
                    )
                BROKER.publish(f"[REBOOT] Reboot command sent to {target_serial}.")
                return self._send_json({"ok": True})

            return self._send_json({"error": "Unknown endpoint"}, status=HTTPStatus.NOT_FOUND)
        finally:
            OP_LOCK.release()


def run_server(host: str = "127.0.0.1", port: int = 8765) -> None:
    server = ThreadingHTTPServer((host, port), OptimizerHandler)
    print(f"Vivo & iQOO Optimizer Dashboard running at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
