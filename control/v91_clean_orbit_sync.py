#!/usr/bin/env python3
"""Quarantine for the former orbit-cleanse entry point.

The purge does not run. The call returns an isolation record and writes neither
the orbit registry nor a ledger.
"""

from pathlib import Path


class V91SynchronousOrbitManager:
    """Holds the former cleanse path in isolation. No file is written."""

    def __init__(self, node_id: str = "VOGELSBERG-NODE-01"):
        self.node_id = node_id
        self.registry_path = Path(__file__).resolve().parent / "orbit_registry.json"
        self.worm_ledger_path = Path("/flash/v91_worm_audit.ledger")

    def execute_synchronized_cleanse(self) -> dict:
        """Refuse the purge. Containment records the pattern and writes nothing."""
        return {
            "node_id": self.node_id,
            "event": "ORBIT_CLEANSE_QUARANTINE",
            "status": "ISOLIERT",
            "files_written": False,
            "objects_purged": 0,
            "reason": (
                "Destruktive Bereinigung ist eingedämmt. "
                "Keine Registry-Löschung, kein Ledger-Write."
            ),
        }


if __name__ == "__main__":
    raise SystemExit(2)
