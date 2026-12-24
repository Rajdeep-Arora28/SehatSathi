"""Exercise the real Streamlit UI against a disposable synthetic workspace."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait(url, processes):
    for _ in range(120):
        if any(p.poll() is not None for p in processes):
            raise RuntimeError("A local service exited before becoming ready.")
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            time.sleep(0.5)
    raise RuntimeError("A local service did not become ready.")


def journey(url, executable):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=executable)
        try:
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            page.set_default_timeout(25000)
            page.goto(url, wait_until="domcontentloaded")
            page.get_by_role("tab", name="Create account").click()
            page.get_by_role("textbox", name="Username").fill("browser_user")
            page.locator('input[type="password"]:visible').fill("SyntheticPassword123!")
            page.get_by_role("button", name="Create account").click()
            page.get_by_text("Hello, browser_user", exact=True).wait_for()
            page.get_by_role("button", name="Load example bill and policy").first.click()
            page.get_by_text("The example bill and policy are saved in your documents.", exact=True).wait_for()
            page.get_by_text("Bill review", exact=True).click()
            page.get_by_role("heading", name="Bill review").wait_for()
            page.get_by_role("button", name="Check this bill").click()
            page.get_by_role("button", name="Save my review").click()
            page.get_by_text("Review saved. Total:", exact=False).wait_for()
            page.get_by_text("Home", exact=True).click()
            page.get_by_text("Reviewed expenses", exact=True).wait_for()
            page.get_by_test_id("stVegaLiteChart").first.wait_for()
            page.get_by_text("Compare", exact=True).click()
            page.get_by_role("button", name="Compare bill and policy").click()
            page.get_by_text("Reviewed bill total", exact=True).wait_for()
            page.get_by_text("Claims", exact=True).click()
            page.get_by_role("button", name="Create checklist").click()
            page.get_by_text("Your claims", exact=True).wait_for()
            page.get_by_text("Assistant", exact=True).click()
            page.get_by_role("button", name="Ask", exact=True).click()
            page.get_by_text("Source excerpts", exact=True).first.wait_for()
            page.set_viewport_size({"width": 390, "height": 844})
            menu = page.get_by_test_id("stExpandSidebarButton")
            try:
                menu.wait_for(state="visible", timeout=5000)
                menu.click()
            except Exception:
                if not page.get_by_role("radio", name="Home").is_visible():
                    raise
            page.get_by_text("Home", exact=True).click()
            page.get_by_text("Hello, browser_user", exact=True).wait_for()
            dimensions = page.evaluate("({width: innerWidth, scroll: document.documentElement.scrollWidth})")
            if dimensions["scroll"] > dimensions["width"] + 2:
                raise AssertionError(f"Horizontal overflow at narrow width: {dimensions}")
        except Exception:
            print(page.locator("body").inner_text()[-3500:], file=sys.stderr)
            raise
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--executable", help="Optional installed Chromium or Chrome executable")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="sehatsaathi-browser-", ignore_cleanup_errors=True) as temp:
        api_port, ui_port = port(), port()
        env = {**os.environ, "SEHATSAATHI_DB": str(Path(temp) / "test.sqlite3"),
               "DATABASE_URL": "", "SEHATSAATHI_API_URL": f"http://127.0.0.1:{api_port}",
               "SEHATSAATHI_SYNTHETIC_ONLY": "true", "SEHATSAATHI_WORKER_ENABLED": "false",
               "SEHATSAATHI_ALLOWED_HOSTS": "127.0.0.1,localhost,testserver",
               "SEHATSAATHI_ENABLE_EXTERNAL_AI": "false"}
        for name in ("SEHATSAATHI_DB_HOST", "SEHATSAATHI_DB_USER", "SEHATSAATHI_DB_PASSWORD",
                     "SEHATSAATHI_EMBEDDING_PATH"):
            env.pop(name, None)
        processes = []
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        with open(Path(temp) / "services.log", "w+", encoding="utf-8") as log:
            try:
                for command in (
                    [sys.executable, "-m", "uvicorn", "app.api:app", "--host", "127.0.0.1",
                     "--port", str(api_port), "--no-access-log"],
                    [sys.executable, "-m", "streamlit", "run", "app/ui.py", "--server.address", "127.0.0.1",
                     "--server.port", str(ui_port), "--server.headless", "true", "--server.fileWatcherType", "none",
                     "--browser.gatherUsageStats", "false"],
                ):
                    processes.append(subprocess.Popen(command, cwd=ROOT, env=env, stdout=log,
                                                      stderr=subprocess.STDOUT, creationflags=flags))
                wait(f"http://127.0.0.1:{api_port}/health/ready", processes)
                wait(f"http://127.0.0.1:{ui_port}/_stcore/health", processes)
                journey(f"http://127.0.0.1:{ui_port}", args.executable)
                print("Browser workflow passed at desktop and narrow widths.")
            except Exception:
                log.flush()
                log.seek(0)
                print(log.read()[-4000:], file=sys.stderr)
                raise
            finally:
                for process in processes:
                    process.terminate()
                for process in processes:
                    try:
                        process.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()


if __name__ == "__main__":
    main()
