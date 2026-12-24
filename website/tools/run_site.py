"""Start the local Vite/Streamlit pair and stop only this checkout's child processes."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
import webbrowser

SITE = Path(__file__).resolve().parents[1]
URL = "http://localhost:5173/simulation/"
STOP = SITE / ".venv" / "stop-request"


def listening(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=0.5):
            return True
    except OSError:
        return False


def ready() -> bool:
    try:
        with urlopen(URL + "_stcore/health", timeout=1) as response:
            return response.read(64).strip() == b"ok"
    except OSError:
        return False


def stop_child(child: subprocess.Popen) -> None:
    if child.poll() is not None:
        return
    # On Windows the venv launcher can spawn a second Python process.
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"], stdout=subprocess.DEVNULL)
    else:
        child.terminate()
    child.wait(timeout=10)


def start(open_browser: bool) -> None:
    if listening("localhost", 5173) or listening("127.0.0.1", 8503):
        if not ready():
            raise RuntimeError("Port 5173 or 8503 is occupied. Close the conflicting server first.")
        print("The local dashboard is already running at", URL)
        if open_browser:
            webbrowser.open(URL)
        return

    STOP.unlink(missing_ok=True)
    commands = [
        [sys.executable, "-m", "streamlit", "run", "traffic_dashboard/app.py",
         "--server.address=127.0.0.1", "--server.port=8503", "--server.baseUrlPath=simulation",
         "--server.headless=true", "--browser.gatherUsageStats=false"],
        ["node", "node_modules/vite/bin/vite.js", "--port", "5173", "--strictPort"],
    ]
    children = []
    try:
        for command in commands:
            children.append(subprocess.Popen(command, cwd=SITE))
        deadline = time.monotonic() + 90
        started = False
        while not STOP.exists():
            if any(child.poll() is not None for child in children):
                raise RuntimeError("A server exited. Check the message above or run setup.bat again.")
            if not started:
                if time.monotonic() > deadline:
                    raise RuntimeError("The dashboard did not respond within 90 seconds.")
                if listening("127.0.0.1", 8503) and listening("localhost", 5173) and ready():
                    print("Dashboard ready at", URL, flush=True)
                    if open_browser:
                        webbrowser.open(URL)
                    started = True
            time.sleep(0.5)
    finally:
        for child in reversed(children):
            stop_child(child)
        STOP.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--stop", action="store_true")
    args = parser.parse_args()
    if args.stop:
        STOP.touch()
        print("Sent a stop request to the launcher in this folder.")
    else:
        try:
            start(not args.no_browser)
        except KeyboardInterrupt:
            pass
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            sys.exit(str(exc))
