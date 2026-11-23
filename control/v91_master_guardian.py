#!/usr/bin/env python3
"""
V91 Master Guardian Daemon
Path: /opt/v91-core-system/control/v91_master_guardian.py
Description: Consolidates all protection mechanisms into a single perpetual loop.
Runs continuously, performing integrity checks, quorum verification, orbit cleanup,
repo hashing, and ledger heartbeat.
All actions are side‑effect‑only (writes to immutable ledger, safe file writes).
No human‑killing logic.
"""

import time
import signal
import sys
from pathlib import Path

# Import existing modules – paths are relative to repository root.
# Assuming they are importable via the repository root being on sys.path.
sys.path.append(str(Path(__file__).resolve().parents[2]))  # add repo root

try:
    from control.v91_clean_orbit_sync import V91SynchronousOrbitManager
except Exception:
    V91SynchronousOrbitManager = None

try:
    from control.v91_rollback_guardian import safe_update_and_verify
except Exception:
    safe_update_and_verify = None

# Placeholder imports for other checks – they may not exist yet.
# We'll define dummy functions if imports fail, ensuring the daemon still runs.

def check_crypto_and_ledger_integrity():
    """Perform crypto key rollover checks and ledger hash verification.
    This implementation re‑uses the existing safe_update_and_verify if available.
    """
    if safe_update_and_verify:
        try:
            safe_update_and_verify()
        except Exception as e:
            print(f"[!] Crypto/ledger check failure: {e}")
    else:
        print("[i] safe_update_and_verify not available – skipping crypto check")


def check_all_sensors_and_connectivity():
    """Run quorum and sensor health checks.
    Currently a stub – replace with real verifier when available.
    """
    print("[i] Sensors and connectivity check – placeholder")


def run_orbit_cleanse():
    if V91SynchronousOrbitManager:
        manager = V91SynchronousOrbitManager()
        try:
            manager.execute_synchronized_cleanse()
        except Exception as e:
            print(f"[!] Orbit cleanse failed: {e}")
    else:
        print("[i] Orbit manager not available – skipping cleanse")


def run_repo_hash():
    """Invoke the repo hasher if present.
    Expected module: control.v91_repo_hasher (provides hash_and_log()).
    """
    try:
        from control.v91_repo_hasher import hash_and_log
        hash_and_log()
    except Exception:
        print("[i] Repo hasher not available – skipping")


def heartbeat():
    ledger_path = Path("/flash/v91_worm_audit.ledger")
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": int(time.time()),
        "event": "MASTER_GUARDIAN_ALIVE",
        "node_id": "VOGELSBERG-NODE-01",
    }
    import json, hashlib
    serialized = json.dumps(entry, sort_keys=True)
    entry["hash"] = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    with ledger_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    print("[+] heartbeat recorded")


def shutdown_handler(signum, frame):
    print("[i] Master Guardian received termination signal, exiting gracefully")
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown_handler)
signal.signal(signal.SIGTERM, shutdown_handler)

def main_loop(interval_seconds: int = 60):
    print("[i] V91 Master Guardian started – entering perpetual loop")
    while True:
        try:
            check_crypto_and_ledger_integrity()
            check_all_sensors_and_connectivity()
            run_orbit_cleanse()
            run_repo_hash()
            heartbeat()
        except Exception as e:
            print(f"[!] Unexpected error in master loop: {e}")
        time.sleep(interval_seconds)

if __name__ == "__main__":
    main_loop()
