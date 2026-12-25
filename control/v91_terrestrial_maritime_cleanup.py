#!/usr/bin/env python3
"""Quarantine for the former terrestrial and maritime cleanup claim.

The call returns an isolation record. It does not write a ledger and it does
not perform a cleanup.
"""


def log_event():
    """Return the quarantine record. Nothing is written."""
    return {
        "event": "TERRESTRIAL_MARITIME_CLEANUP_QUARANTINE",
        "node_id": "VOGELSBERG-NODE-01",
        "sequence_id": 989,
        "status": "ISOLIERT",
        "files_written": False,
    }


if __name__ == "__main__":
    raise SystemExit(2)
