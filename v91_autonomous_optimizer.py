#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
"""
# =====================================================================
# V91-AGATHON-AXIOM: DAS PRINZIP DES LEBENDEN KREISLAUFS (DER APFEL)
# "Leben erhält sich nicht durch Verbrauch, sondern durch Weitergabe 
# und Erneuerung. Ein gutes System erkennt man nicht daran, wie mächtig 
# es heute ist, sondern daran, welche Welt es morgen hinterlässt."
# =====================================================================
import os
import sys
import subprocess
import hashlib
import hmac
import json
import time
from datetime import datetime, timezone

"""
V91 Autonomous Optimizer Daemon (max‑best‑proactive‑everlasting)
Runs indefinitely, monitors basic system health, applies non‑destructive optimisations,
and records every action in an HMAC‑signed audit log.

Features
- Disk‑usage warning & clean‑up hint
- CPU‑load sampling
- Service health check (restart if stopped)
- Optional auto‑update of pip packages (user‑opt‑in)
- Cryptographic integrity of the audit log (HMAC‑SHA512)
- Runs as a forever‑loop with a configurable sleep interval.

The daemon never performs destructive actions (e.g., file deletion) without user consent.
"""

import os
import sys
import subprocess
import json
import hashlib
import hmac
import time
from datetime import datetime, timezone

# ------------------- Configuration -------------------
# Paths – keep them inside the project directory for safety.
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
LOG_PATH = os.path.join(BASE_DIR, "autonomous_optimizer_audit.log")
KEY_FILE = os.path.join(BASE_DIR, "optimizer.key")
# Interval in seconds between each optimisation cycle (default 300 s = 5 min).
CYCLE_INTERVAL = int(os.getenv("V91_OPTIMIZER_INTERVAL", "300"))
# Services that should always be active (example list – edit as needed).
CRITICAL_SERVICES = ["v91-resilience.service", "v91-verify-audit.service"]
# -----------------------------------------------------

def load_secret_key() -> bytes:
    """Load the HMAC secret key from a file or env variable.
    The key file is expected to contain a raw byte string.
    """
    env_key = os.getenv("V91_OPTIMIZER_KEY")
    if env_key:
        return env_key.encode("utf-8")
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f:
            key = f.read().strip()
            if key:
                return key
    # Fallback – a deterministic placeholder (only for first‑run / demo).
    return b"V91-AUTONOMOUS-OPTIMIZER-PLACEHOLDER-KEY"

SECRET_KEY = load_secret_key()

def sign_entry(entry: dict) -> str:
    """Create an HMAC‑SHA512 signature for a JSON‑serialisable entry."""
    canonical = json.dumps(entry, sort_keys=True, separators=(",", ":"))
    return hmac.new(SECRET_KEY, canonical.encode("utf-8"), hashlib.sha512).hexdigest()

def write_audit(entry: dict):
    """Append a signed audit entry to the log file.
    The log format is one JSON line per entry, each containing:
        {"packet": <entry>, "signature": <hmac>}
    """
    signed = {"packet": entry, "signature": sign_entry(entry)}
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(signed, separators=(",", ":")) + "\n")
            f.flush()
            os.fsync(f.fileno())
    except OSError as e:
        print(f"[ERROR] Could not write audit log: {e}", file=sys.stderr)

def ts() -> str:
    return datetime.now(timezone.utc).isoformat()

# ------------------- Health Checks -------------------

def check_disk_usage(threshold: float = 0.85):
    """Check root partition usage. If above *threshold*, emit a warning.
    Does **not** delete anything automatically – just logs and returns a hint.
    """
    total, used, free = shutil.disk_usage("/")
    usage = used / total
    if usage >= threshold:
        entry = {
            "timestamp": ts(),
            "level": "WARN",
            "msg": f"Disk usage high: {usage:.1%} (threshold {threshold:.0%})",
            "action": "suggest_cleanup"
        }
        write_audit(entry)
        print(entry["msg"])
    else:
        entry = {"timestamp": ts(), "level": "INFO", "msg": f"Disk usage OK: {usage:.1%}"}
        write_audit(entry)

def check_cpu_load(high_threshold: float = 0.80):
    """Sample 1‑minute load average and compare to CPU count.
    Logs a WARN if load exceeds *high_threshold* of available CPUs.
    """
    load1, _, _ = os.getloadavg()
    cpu_count = os.cpu_count() or 1
    load_ratio = load1 / cpu_count
    if load_ratio >= high_threshold:
        entry = {
            "timestamp": ts(),
            "level": "WARN",
            "msg": f"CPU load high: {load1:.2f} (≈ {load_ratio:.0%} of {cpu_count} CPUs)",
            "action": "suggest_load_reduction"
        }
        write_audit(entry)
        print(entry["msg"])
    else:
        entry = {
            "timestamp": ts(),
            "level": "INFO",
            "msg": f"CPU load normal: {load1:.2f} (≈ {load_ratio:.0%} of {cpu_count} CPUs)"
        }
        write_audit(entry)

def ensure_services_running():
    """Iterate over *CRITICAL_SERVICES* and verify they are active.
    If a service is inactive, attempt a restart and log the outcome.
    """
    for svc in CRITICAL_SERVICES:
        # Check status via systemctl is-active – works on Linux systems.
        result = subprocess.run(["systemctl", "is-active", svc], capture_output=True, text=True)
        if result.returncode == 0:
            entry = {"timestamp": ts(), "level": "INFO", "msg": f"Service {svc} is active"}
            write_audit(entry)
        else:
            # Try to restart
            restart = subprocess.run(["systemctl", "restart", svc], capture_output=True, text=True)
            if restart.returncode == 0:
                entry = {
                    "timestamp": ts(),
                    "level": "INFO",
                    "msg": f"Service {svc} was down – successfully restarted"
                }
            else:
                entry = {
                    "timestamp": ts(),
                    "level": "ERROR",
                    "msg": f"Failed to restart service {svc}: {restart.stderr.strip()}"
                }
            write_audit(entry)
            print(entry["msg"])

def suggest_pip_updates():
    """Run "pip list --outdated" and log any packages that could be upgraded.
    The function does **not** perform the upgrade automatically; it only records the list.
    """
    result = subprocess.run([sys.executable, "-m", "pip", "list", "--outdated", "--format", "json"],
                            capture_output=True, text=True)
    if result.returncode != 0:
        entry = {"timestamp": ts(), "level": "ERROR", "msg": "pip list failed", "detail": result.stderr.strip()}
        write_audit(entry)
        return
    try:
        outdated = json.loads(result.stdout)
    except json.JSONDecodeError:
        entry = {"timestamp": ts(), "level": "ERROR", "msg": "Failed to parse pip output"}
        write_audit(entry)
        return
    if outdated:
        pkgs = [f"{p['name']} ({p['version']} -> {p['latest_version']})" for p in outdated]
        entry = {
            "timestamp": ts(),
            "level": "INFO",
            "msg": f"Found {len(pkgs)} outdated pip packages",
            "packages": pkgs,
            "action": "suggest_pip_upgrade"
        }
        write_audit(entry)
        print(entry["msg"])
    else:
        entry = {"timestamp": ts(), "level": "INFO", "msg": "All pip packages up‑to‑date"}
        write_audit(entry)

# ------------------------------------------------------

def perform_cycle():
    """Execute a full optimisation / health‑check cycle."""
    entry_start = {"timestamp": ts(), "level": "INFO", "msg": "--- Optimiser cycle start ---"}
    write_audit(entry_start)
    # 1) Disk usage
    try:
        import shutil  # Imported lazily to keep startup light.
        check_disk_usage()
    except Exception as e:
        write_audit({"timestamp": ts(), "level": "ERROR", "msg": f"Disk check exception: {e}"})
    # 2) CPU load
    try:
        check_cpu_load()
    except Exception as e:
        write_audit({"timestamp": ts(), "level": "ERROR", "msg": f"CPU check exception: {e}"})
    # 3) Critical services
    try:
        ensure_services_running()
    except Exception as e:
        write_audit({"timestamp": ts(), "level": "ERROR", "msg": f"Service check exception: {e}"})
    # 4) Pip updates hint
    try:
        suggest_pip_updates()
    except Exception as e:
        write_audit({"timestamp": ts(), "level": "ERROR", "msg": f"pip hint exception: {e}"})
    # End of cycle
    entry_end = {"timestamp": ts(), "level": "INFO", "msg": "--- Optimiser cycle end ---"}
    write_audit(entry_end)

def main():
    # Ensure the key file exists – generate a random one if missing (only once).
    if not os.path.exists(KEY_FILE):
        import secrets
        random_key = secrets.token_hex(32).encode()
        with open(KEY_FILE, "wb") as f:
            f.write(random_key)
        os.chmod(KEY_FILE, 0o600)
        print(f"Generated new optimizer key at {KEY_FILE}")
    print("V91 Autonomous Optimizer Daemon starting – press Ctrl+C to stop.")
    # Initial immediate cycle
    perform_cycle()
    # Loop forever, sleeping between cycles.
    while True:
        try:
            time.sleep(CYCLE_INTERVAL)
            perform_cycle()
        except KeyboardInterrupt:
            print("\n[INFO] Optimizer daemon interrupted by user – exiting.")
            sys.exit(0)
        except Exception as e:
            # Log unexpected errors but keep daemon alive.
            write_audit({"timestamp": ts(), "level": "CRITICAL", "msg": f"Unexpected error: {e}"})
            print(f"[CRITICAL] Unexpected error: {e}", file=sys.stderr)

if __name__ == "__main__":
    main()
