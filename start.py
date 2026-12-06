"""One-command launcher for the Vivo & iQOO Non-Root Optimizer Dashboard."""

from __future__ import annotations

import threading
import time
import webbrowser

from backend.server import run_server


def main() -> None:
    url = "http://127.0.0.1:8765"
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    run_server(host="127.0.0.1", port=8765)


if __name__ == "__main__":
    main()
