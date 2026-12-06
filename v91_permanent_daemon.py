#!/usr/bin/env python3
"""
V91 Permanent Daemon
--------------------
Runs the V91 Autarky Controller continuously (once per day) and ensures
self‑recovery on failure. Intended to be installed as a Windows Service
(using `sc.exe` or NSSM) so the system stays in the *max‑best* perpetual
state.
"""

import subprocess
import sys
import time
import os
import traceback
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------
# Configuration – can be overridden by environment variables
# ---------------------------------------------------------------------
BASE_DIR = Path(__file__).parent
CONTROLLER_SCRIPT = BASE_DIR / "v91_autarky_controller.py"
# Interval in seconds between runs (default: 24 h). Use a smaller value for
# testing (e.g. 300 for 5 min).
RUN_INTERVAL = int(os.getenv("V91_RUN_INTERVAL", str(24 * 60 * 60)))
# Log file – written in append mode. The daemon itself does not rotate
# logs; external log‑rotation can be used if needed.
LOG_FILE = BASE_DIR / "v91_permanent_daemon.log"

def log(message: str) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{timestamp}] {message}\n")
        f.flush()
        os.fsync(f.fileno())

def run_controller() -> None:
    """Execute the autarky controller script and capture its output.
    Any non‑zero exit code is treated as a failure and logged.
    """
    try:
        result = subprocess.run(
            [sys.executable, str(CONTROLLER_SCRIPT)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            log(
                f"[ERROR] Controller exited with code {result.returncode}. "
                f"stderr: {result.stderr.strip()}"
            )
        else:
            log(f"[INFO] Controller succeeded. stdout: {result.stdout.strip()}")
    except Exception as exc:
        log(f"[EXCEPTION] Failed to run controller: {exc}\n{traceback.format_exc()}")

def main() -> None:
    log("--- V91 Permanent Daemon STARTED ---")
    while True:
        start = time.time()
        run_controller()
        # Sleep the remainder of the interval, accounting for execution time.
        elapsed = time.time() - start
        sleep_time = max(0, RUN_INTERVAL - elapsed)
        log(f"[INFO] Sleeping for {sleep_time:.0f} seconds until next run.")
        time.sleep(sleep_time)

if __name__ == "__main__":
    main()
