#!/usr/bin/env python3
"""
V91 Master Gateway – Integrity Verifier

This script is intended to run as a systemd service (or any daemon manager).
It continuously verifies the WORM ledger (`audit_ledger.jsonl`) for tamper‑evidence
using the HMAC‑SHA256 signature that each record receives from the FastAPI
Gateway (`dark_gateway_main.py`).

The script can be invoked once (single‑run) or in a loop with a sleep interval.
When run as a service, the `Restart=on-failure` policy in the unit file will
ensure the process is kept alive.
"""

import os
import json
import hmac
import hashlib
import time
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration – can be overridden via environment variables
# ---------------------------------------------------------------------------
AUDIT_LOG_PATH = os.getenv("V91_AUDIT_LOG_PATH", "audit_ledger.jsonl")
SECRET_KEY = os.getenv(
    "V91_MASTER_KEY", "v91-secure-audit-master-key"
).encode("utf-8")
# Verify every N seconds when running in daemon mode (default: 300 s)
VERIFY_INTERVAL = int(os.getenv("V91_VERIFY_INTERVAL", "300"))

def verify_system_integrity() -> str:
    """Read the ledger line‑by‑line, recompute the HMAC, and compare.

    Returns a short status message. Raises ``ValueError`` on any mismatch.
    """
    ledger_path = Path(AUDIT_LOG_PATH)
    if not ledger_path.is_file():
        return "Ledger im Genesis‑Zustand (keine Einträge)."

    with ledger_path.open("r", encoding="utf-8") as f:
        lines = f.readlines()

    for idx, line in enumerate(lines, start=1):
        line = line.strip()
        if not line:
            continue
        record = json.loads(line)
        stored_sig = record.pop("hmac_signature", None)
        if stored_sig is None:
            raise ValueError(f"Zeile {idx}: fehlende HMAC‑Signatur.")
        # Re‑compute HMAC over the canonical JSON representation
        calc_sig = hmac.new(
            SECRET_KEY,
            json.dumps(record, sort_keys=True).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(calc_sig, stored_sig):
            raise ValueError(f"Integritätsbruch in Zeile {idx} detektiert!")
    return f"Alle {len(lines)} Datensätze des WORM‑Ledgers mathematisch verifiziert."

def main_loop(single_run: bool = False):
    """Run verification either once (single_run) or continuously.
    """
    while True:
        try:
            status_msg = verify_system_integrity()
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {status_msg}")
        except Exception as exc:
            # In a daemon context we log the error and continue – the
            # systemd ``Restart=on-failure`` will restart the process if the
            # script crashes.
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] ERROR: {exc}")
        if single_run:
            break
        time.sleep(VERIFY_INTERVAL)

if __name__ == "__main__":
    # By default run as a daemon; use ``--once`` for a one‑off check.
    import argparse
    parser = argparse.ArgumentParser(description="V91 Ledger Integrity Daemon")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Perform a single verification and exit",
    )
    args = parser.parse_args()
    main_loop(single_run=args.once)
