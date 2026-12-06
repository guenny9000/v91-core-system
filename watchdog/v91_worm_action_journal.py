#!/usr/bin/env python3
"""
V91-MODULE: v91_worm_action_journal.py
Zweck: Schritt 3/3 - Verknüpfung der freigegebenen Mediator-Aktionen 
       mit der append-only WORM SHA-256 Hash-Kette.
"""

import os
import json
import time
import hashlib
from typing import List, Dict, Any

class WormActionJournal:
    def __init__(self, journal_file: str = "v91_action_worm_ledger.jsonl"):
        self.journal_file = journal_file
        self.last_hash = self._recover_last_hash()

    def _recover_last_hash(self) -> str:
        """Liest den letzten Hash aus der Ledger-Datei oder initialisiert ihn."""
        if not os.path.exists(self.journal_file):
            return "0" * 64
        try:
            last_line = ""
            with open(self.journal_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        last_line = line
            if last_line:
                data = json.loads(last_line)
                return data.get("hash", "0" * 64)
        except Exception:
            pass
        return "0" * 64

    def commit_actions(self, approved_actions: List[Dict[str, Any]], cki_index: float) -> Dict[str, Any]:
        """
        Versiegelt freigegebene Aktionen revisionsfest in der WORM-Hashkette.
        """
        timestamp = time.time()
        payload = {
            "timestamp_utc": timestamp,
            "cki_index": cki_index,
            "approved_actions": approved_actions,
            "action_count": len(approved_actions)
        }
        
        payload_str = json.dumps(payload, sort_keys=True)
        current_hash = hashlib.sha256((payload_str + self.last_hash).encode('utf-8')).hexdigest()
        
        record = {
            "payload": payload,
            "prev_hash": self.last_hash,
            "hash": current_hash
        }
        
        with open(self.journal_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")
            
        self.last_hash = current_hash
        return record

if __name__ == "__main__":
    from v91_outcome_mediator import ConflictMediator

    mediator = ConflictMediator(cki_threshold=0.5)
    sample_proposals = [
        {"action_type": "rebalance_nodes", "priority": 5},
        {"action_type": "isolate_node", "priority": 9}
    ]
    current_cki = 0.25
    approved = mediator.resolve_conflicts(sample_proposals, current_cki=current_cki)
    
    journal = WormActionJournal()
    entry = journal.commit_actions(approved, cki_index=current_cki)
    print(f"[WORM JOURNAL] Aktionen versiegelt. Hash: {entry['hash'][:16]}... (Prev: {entry['prev_hash'][:16]}...)")
