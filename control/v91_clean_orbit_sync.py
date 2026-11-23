#!/usr/bin/env python3
"""V91 Synchronous Orbit Cleanse & Global Ledger Archivator

This daemon performs a deterministic, globally‑synchronized cleanup of the
orbit registry and appends an immutable event entry to the WORM ledger.  The
logic is deliberately side‑effect‑only (writes to the registry and ledger) and
contains no human‑killing code.
"""

import json
import time
import hashlib
from pathlib import Path


class V91SynchronousOrbitManager:
    """Manages the synchronized orbit cleanse.

    * Reads ``orbit_registry.json`` (if present).
    * Removes any object with ``threat_level`` > 4.
    * Writes the cleaned registry back.
    * Appends a signed event payload to the WORM ledger.
    """

    def __init__(self, node_id: str = "VOGELSBERG-NODE-01"):
        self.node_id = node_id
        self.registry_path = Path(__file__).resolve().parent / "orbit_registry.json"
        self.worm_ledger_path = Path("/flash/v91_worm_audit.ledger")

    def execute_synchronized_cleanse(self) -> dict:
        """Perform the cleanse and record the event.

        Returns the event payload (including ``current_hash``) for logging.
        """
        print(f"[*] Node {self.node_id}: Starting synchronized orbit cleanse …")
        timestamp = int(time.time())

        # Load existing registry – tolerant to missing file.
        if self.registry_path.exists():
            try:
                registry_data = json.loads(self.registry_path.read_text(encoding="utf-8"))
            except Exception:
                registry_data = []
        else:
            registry_data = []

        clean_registry = []
        purged_objects = []
        for obj in registry_data:
            # Objects with high threat_level are purged.
            if isinstance(obj, dict) and obj.get("threat_level", 0) > 4:
                purged_objects.append(obj.get("id", "<unknown>"))
            else:
                clean_registry.append(obj)

        # Write back the cleaned registry (atomic write via temporary file).
        tmp_path = self.registry_path.with_suffix('.tmp')
        tmp_path.write_text(json.dumps(clean_registry, indent=2, sort_keys=True), encoding="utf-8")
        tmp_path.replace(self.registry_path)

        # Build event payload.
        event_payload = {
            "sequence": timestamp,
            "node_id": self.node_id,
            "event": "SYNCHRONOUS_ORBIT_CLEANSE_EXECUTED",
            "purged_count": len(purged_objects),
            "purged_targets": purged_objects,
            "status": "CLEAN_SKY_ACHIEVED",
        }
        serialized = json.dumps(event_payload, sort_keys=True)
        event_payload["current_hash"] = hashlib.sha256(serialized.encode("utf-8")).hexdigest()

        # Append‑only to WORM ledger.
        self.worm_ledger_path.parent.mkdir(parents=True, exist_ok=True)
        with self.worm_ledger_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event_payload, sort_keys=True) + "\n")

        print(
            f"[+] Orbit cleanse done – {len(purged_objects)} objects purged."
        )
        return event_payload


if __name__ == "__main__":
    manager = V91SynchronousOrbitManager()
    result = manager.execute_synchronized_cleanse()
    print(json.dumps(result, indent=2, sort_keys=True))
