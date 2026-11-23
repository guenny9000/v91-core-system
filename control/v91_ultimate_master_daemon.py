#!/usr/bin/env python3
"""
V91 Ultimate Master Daemon
Path: /opt/v91-core-system/control/v91_ultimate_master_daemon.py
Description: Single perpetual process that integrates all V91 protection mechanisms:
- Crypto key rollover & ledger integrity
- Sensor/quorum/ethics verification
- Synchronous orbit cleanse
- Repository Merkle‑hash verification
- Vital resource collection & P2P synchronization
- Heartbeat logging to immutable ledger
All actions are side‑effect‑only (writes to ledger, safe file writes). No human‑killing logic.
"""

import time, signal, sys, json, hashlib
from pathlib import Path

# Add repository root to sys.path for relative imports.
sys.path.append(str(Path(__file__).resolve().parents[2]))

# Optional imports – missing modules are tolerated to keep daemon alive.
try:
    from control.v91_clean_orbit_sync import V91SynchronousOrbitManager
except Exception:
    V91SynchronousOrbitManager = None

try:
    from control.v91_rollback_guardian import safe_update_and_verify
except Exception:
    safe_update_and_verify = None

try:
    from control.v91_repo_hasher import hash_and_log
except Exception:
    hash_and_log = None

try:
    from control.v91_resource_sync import run_resource_sync
except Exception:
    run_resource_sync = None

# ---------------------------------------------------------------------------
# Helper functions for each subsystem
# ---------------------------------------------------------------------------

def check_crypto_and_ledger_integrity():
    """Performs key‑rollover checks and ledger hash verification.
    Uses `safe_update_and_verify` if available; otherwise logs a placeholder.
    """
    if safe_update_and_verify:
        try:
            safe_update_and_verify()
        except Exception as e:
            print(f"[!] Crypto/ledger integrity failure: {e}")
    else:
        print("[i] safe_update_and_verify not present – skipping crypto check")


def check_all_sensors_and_connectivity():
    """Placeholder for quorum, sensor health, and ethics gate checks.
    Replace with real implementation when available.
    """
    print("[i] Sensors & connectivity check – placeholder")


def run_orbit_cleanse():
    if V91SynchronousOrbitManager:
        try:
            V91SynchronousOrbitManager().execute_synchronized_cleanse()
        except Exception as e:
            print(f"[!] Orbit cleanse error: {e}")
    else:
        print("[i] Orbit manager missing – skip cleanse")


def run_repo_hash():
    if hash_and_log:
        try:
            hash_and_log()
        except Exception as e:
            print(f"[!] Repo hasher error: {e}")
    else:
        print("[i] Repo hasher not available – skip")


def sync_resources():
    if run_resource_sync:
        try:
            run_resource_sync()
        except Exception as e:
            print(f"[!] Resource sync error: {e}")
    else:
        print("[i] Resource sync module missing – skip")


def heartbeat():
    ledger = Path("/flash/v91_worm_audit.ledger")
    ledger.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "timestamp": int(time.time()),
        "event": "MASTER_DAEMON_HEARTBEAT",
        "node_id": "VOGELSBERG-NODE-01",
    }
    serialized = json.dumps(entry, sort_keys=True)
    entry["hash"] = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    with ledger.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    # Minimal console output – a single dot represents the beat.
    print(".", end="", flush=True)

# ---------------------------------------------------------------------------
# Graceful shutdown handling
# ---------------------------------------------------------------------------

def shutdown(signum, frame):
    print("\n[i] Ultimate Master Daemon received termination signal – exiting gracefully")
    sys.exit(0)

signal.signal(signal.SIGINT, shutdown)
signal.signal(signal.SIGTERM, shutdown)

# ---------------------------------------------------------------------------
# Main perpetual loop (1‑second interval)
# ---------------------------------------------------------------------------
def main_loop():
    print("[i] V91 Ultimate Master Daemon started – entering perpetual verification loop")
    while True:
        try:
            check_crypto_and_ledger_integrity()
            check_all_sensors_and_connectivity()
            run_orbit_cleanse()
            run_repo_hash()
            sync_resources()
            heartbeat()
        except Exception as e:
            print(f"[!] Unexpected error in main loop: {e}")
        time.sleep(1)

if __name__ == "__main__":
    main_loop()
