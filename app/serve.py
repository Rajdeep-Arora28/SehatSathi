"""Run the API and Streamlit UI behind one public Render web-service port."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from app.db_config import database_url


def wait_for_api(process: subprocess.Popen, timeout_seconds: int = 60) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline and process.poll() is None:
        try:
            with urllib.request.urlopen("http://127.0.0.1:8000/health/ready", timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError):
            time.sleep(0.4)
    return False


def stop(processes: list[subprocess.Popen]) -> None:
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        if process.poll() is None:
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)


def main() -> int:
    port = os.getenv("PORT", "8501")
    ui_bind_address = os.getenv("SEHATSAATHI_UI_BIND_ADDRESS", "127.0.0.1")
    if os.getenv("SEHATSAATHI_REQUIRE_POSTGRES", "false").casefold() in {"1", "true", "yes"} and not database_url():
        print("DATABASE_URL is required for this deployment; refusing ephemeral SQLite storage.", file=sys.stderr, flush=True)
        return 2
    os.environ.setdefault("SEHATSAATHI_API_URL", "http://127.0.0.1:8000")
    processes: list[subprocess.Popen] = []
    stopping = False

    def request_stop(_signum, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)

    api = subprocess.Popen([
        sys.executable, "-m", "uvicorn", "app.api:app",
        "--host", "127.0.0.1", "--port", "8000", "--no-access-log",
    ])
    processes.append(api)
    if not wait_for_api(api):
        print("API did not become ready within 60 seconds.", file=sys.stderr, flush=True)
        stop(processes)
        return 1

    ui = subprocess.Popen([
        sys.executable, "-m", "streamlit", "run", "app/ui.py",
        "--server.address", ui_bind_address, "--server.port", port,
        "--browser.gatherUsageStats", "false",
    ])
    processes.append(ui)

    try:
        while not stopping:
            for process in processes:
                code = process.poll()
                if code is not None:
                    print(f"A SehatSathi service exited with status {code}.", file=sys.stderr, flush=True)
                    return 1 if code != 0 else 0
            time.sleep(0.5)
    finally:
        stop(processes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
