#!/usr/bin/env python3
"""
V91 Resource Synchronization Daemon
Path: /opt/v91-core-system/control/v91_resource_sync.py
Description: Collects vital local resource metrics (water lock, energy mesh,
regional buffers) and atomically synchronizes them across configured P2P nodes.
All operations are side‑effect‑only (writes to immutable ledger, safe file writes).
No human‑killing logic.
"""

import json
import time
import hashlib
from pathlib import Path
import sys

# Configuration – adjust as needed.
LOCAL_DATA_DIR = Path("/opt/v91-core-system/data/resources")
SYNC_DIR = Path("/opt/v91-core-system/data/sync")
PEER_NODES = ["Alsfeld", "Lauterbach", "Schotten"]
LEDGER_PATH = Path("/flash/v91_worm_audit.ledger")

def _load_json(file_path: Path) -> dict:
    if not file_path.exists():
        return {}
    try:
        return json.loads(file_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"[!] Failed to parse {file_path}: {e}")
        return {}

def collect_local_resources() -> dict:
    """Collects the three vital resource categories.
    Expected files (JSON) in LOCAL_DATA_DIR:
      - water_lock.json
      - energy_mesh.json
      - regional_buffers.json
    Returns a dict with timestamps and merged data.
    """
    resources = {}
    for name in ["water_lock", "energy_mesh", "regional_buffers"]:
        path = LOCAL_DATA_DIR / f"{name}.json"
        resources[name] = _load_json(path)
    resources["collected_at"] = int(time.time())
    return resources

def _write_atomic(target: Path, data: dict):
    tmp = target.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(target)

def sync_to_peers(payload: dict):
    """Writes the payload to a node‑specific file for each peer.
    The write is atomic; peers are expected to watch SYNC_DIR for new files.
    """
    for peer in PEER_NODES:
        peer_path = SYNC_DIR / f"{peer.lower()}_resources.json"
        _write_atomic(peer_path, payload)
        print(f"[+] Synced resources to {peer} ({peer_path})")

def log_to_ledger(entry: dict):
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(entry, sort_keys=True)
    entry["hash"] = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    with LEDGER_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
    print("[+] Ledger entry recorded for resource sync")

def run_resource_sync():
    payload = collect_local_resources()
    if not payload:
        print("[i] No resource data collected – skipping sync")
        return
    sync_to_peers(payload)
    ledger_entry = {
        "timestamp": int(time.time()),
        "event": "RESOURCE_SYNC_COMPLETED",
        "node_id": "VOGELSBERG-NODE-01",
        "payload_hash": hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest(),
    }
    log_to_ledger(ledger_entry)

if __name__ == "__main__":
    run_resource_sync()
