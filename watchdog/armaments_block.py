# armaments_block.py
"""
Interceptor script for V91 Armaments Ban.
Runs in READ_ONLY_AUDIT_MODE: logs enforcement actions to a tamper-evident WORM ledger.
Guards: ISOLATE_NOT_DESTROY, 100% Lebensschutz, Zero Violence.
"""
import os
import json
import hashlib
import time
import threading

LEDGER_PATH = os.path.join(os.path.dirname(__file__), "v91_armor_ban_ledger.jsonl")
_LOCK = threading.Lock()

def _hash_entry(entry: str, prev_hash: str) -> str:
    """Compute SHA-256 over previous hash + entry JSON string."""
    data = (prev_hash + entry).encode("utf-8")
    return hashlib.sha256(data).hexdigest()

def _load_last_hash() -> str:
    """Read the last line of the ledger and return its stored hash.
    If the ledger does not exist or is empty, return a genesis hash of 64 zeros.
    """
    if not os.path.exists(LEDGER_PATH):
        return "0" * 64
    with open(LEDGER_PATH, "r", encoding="utf-8") as f:
        last_line = None
        for line in f:
            if line.strip():
                last_line = line
        if not last_line:
            return "0" * 64
        try:
            record = json.loads(last_line)
            return record.get("hash", "0" * 64)
        except json.JSONDecodeError:
            return "0" * 64

def enforce_armaments_ban(node_id: str, sector: str, reason: str = "policy_violation") -> dict:
    """Append a ledger entry describing a lockdown/isolation of node_id in sector.
    Returns the ledger record that was written.
    """
    timestamp = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    payload = {
        "node_id": node_id,
        "sector": sector,
        "reason": reason,
        "timestamp": timestamp,
        "mode": "READ_ONLY_AUDIT_MODE",
        "ethical_boundary": "ISOLATE_NOT_DESTROY",
        "system_drift": "0.00000000/3"
    }
    entry_json = json.dumps(payload, separators=(',', ':'), sort_keys=True)
    with _LOCK:
        prev_hash = _load_last_hash()
        entry_hash = _hash_entry(entry_json, prev_hash)
        record = {
            "prev_hash": prev_hash,
            "hash": entry_hash,
            "payload": payload,
        }
        with open(LEDGER_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")
    return record

if __name__ == "__main__":
    import sys
    node = sys.argv[1] if len(sys.argv) > 1 else "LOBBY-NODE-GLOBAL-01"
    sec = sys.argv[2] if len(sys.argv) > 2 else "DEFENSE_PROCUREMENT"
    rec = enforce_armaments_ban(node, sec)
    print("V91 Ledger Entry Written:")
    print(json.dumps(rec, indent=2))
