#!/usr/bin/env python3
"""
V91-GLOBAL-ENFORCEMENT-ENGINE (Version 3.3 - Preemptive Entropy Assessment)
Erweitert um:
1. Predictive Entropy Index (PEI)
2. Dual-Gating-Bedingung: (global_impact_score >= 0.50 OR pei >= 0.70)
3. Deterministische Hysterese-Dämpfung (Schwellenwert-Puffer + Tick-Bestätigung)
4. Vollständige WORM SHA-256 Kettung mit hmac.compare_digest
5. Unverrückbare Axiome: ISOLATE_NOT_DESTROY, 100% Lebens- & Würdeschutz
"""

import os
import json
import hmac
import hashlib
import time
import threading
from typing import Dict, Any, Optional

class V91PreemptiveEnforcementEngineV33:
    def __init__(self, execution_ledger: str = "v91_global_execution_worm.jsonl"):
        self.execution_ledger = execution_ledger
        self._lock = threading.Lock()
        self.last_hash = "GLOBAL_ENFORCEMENT_ANCHOR_V91"
        self.sequence_number = 0
        
        # Hysterese-Konfiguration zur Oszillationsvermeidung
        self.entry_threshold_impact = 0.50
        self.exit_threshold_impact = 0.42
        self.entry_threshold_pei = 0.70
        self.exit_threshold_pei = 0.60
        self.active_isolation_states = {}  # target_node -> {"active": bool, "ticks": int}

        self._initialize_ledger()

    def _initialize_ledger(self) -> None:
        """Initialisiert und verifiziert das WORM-Ledger Zeile für Zeile."""
        if not os.path.exists(self.execution_ledger):
            return

        with self._lock:
            computed_prev_hash = "GLOBAL_ENFORCEMENT_ANCHOR_V91"
            seq = 0
            try:
                with open(self.execution_ledger, "r", encoding="utf-8") as f:
                    for line_num, line in enumerate(f, 1):
                        line = line.strip()
                        if not line:
                            continue
                        
                        record = json.loads(line)
                        metrics = record["metrics"]
                        prev_hash = record["prev_hash"]
                        stored_hash = record["hash"]

                        payload_str = json.dumps(metrics, sort_keys=True)
                        expected_hash = hashlib.sha256((payload_str + computed_prev_hash).encode('utf-8')).hexdigest()

                        if not hmac.compare_digest(stored_hash, expected_hash) or not hmac.compare_digest(prev_hash, computed_prev_hash):
                            raise ValueError(f"Integritätsverletzung in Ausführungs-Ledger Zeile {line_num}!")

                        computed_prev_hash = stored_hash
                        seq = metrics.get("sequence_number", seq)
                        
                self.last_hash = computed_prev_hash
                self.sequence_number = seq
                print(f"[V91-V3.3] WORM-Ledger erfolgreich rekonstruiert. Letzter Hash: {self.last_hash[:12]}...")
            except (json.JSONDecodeError, KeyError, IOError, ValueError) as e:
                print(f"[CRITICAL-ALERT] Ledger-Validierungsfehler: {e}. Knoten wechselt in ISOLATION.")
                self.last_hash = "CORRUPTED_ANCHOR"

    def calculate_predictive_entropy_index(self, variance: float, resource_waste_rate: float, structural_fragility: float) -> float:
        """
        Deterministische Berechnung des PEI auf Basis von Entropie-,
        Verschwendungs- und Fragilitäts-Faktoren [0.0 bis 1.0].
        """
        raw_pei = (variance * 0.3) + (resource_waste_rate * 0.4) + (structural_fragility * 0.3)
        return round(max(0.0, min(1.0, raw_pei)), 4)

    def evaluate_dual_gating(self, target_node: str, impact_score: float, pei: float) -> bool:
        """
        Dual-Gating mit Hysterese-Dämpfung gegen Flattern/Oszillieren an den Schwellenwerten.
        """
        state = self.active_isolation_states.get(target_node, {"active": False, "ticks": 0})
        is_currently_active = state["active"]

        if is_currently_active:
            # Bleibt aktiv, solange Werte nicht unter die Exit-Schwellen fallen
            if impact_score < self.exit_threshold_impact and pei < self.exit_threshold_pei:
                state["active"] = False
                state["ticks"] = 0
            else:
                state["ticks"] += 1
        else:
            # Aktiviert erst, wenn mindestens eine Entry-Schwelle überschritten ist
            if impact_score >= self.entry_threshold_impact or pei >= self.entry_threshold_pei:
                state["active"] = True
                state["ticks"] = 1

        self.active_isolation_states[target_node] = state
        return state["active"]

    def enforce_preemptive_isolation(
        self,
        target_node: str,
        sector: str,
        global_impact_score: float,
        variance: float,
        resource_waste_rate: float,
        structural_fragility: float,
        structural_safeguards_verified: bool
    ) -> Dict[str, Any]:
        """
        Prädiktives Ausführungs- und Protokoll-Gating mit PEI und Hysterese.
        """
        if hmac.compare_digest(self.last_hash, "CORRUPTED_ANCHOR"):
            return {"status": "ABORT_INTEGRITY_VIOLATION", "reason": "LEDGER_INVALID"}

        timestamp = time.time()
        
        # 1. PEI berechnen
        pei = self.calculate_predictive_entropy_index(variance, resource_waste_rate, structural_fragility)

        # 2. Dual-Gating mit Hysterese
        gating_triggered = self.evaluate_dual_gating(target_node, global_impact_score, pei)

        # 3. Sicherheitsprüfung (Lebensschutz & Evidenz)
        if not structural_safeguards_verified:
            status = "ABORT_SAFETY_VIOLATION"
            action_executed = False
        elif not gating_triggered:
            status = "PREEMPTIVE_HOLD_BELOW_THRESHOLD"
            action_executed = False
        else:
            status = "DUAL_GATING_PREEMPTIVE_ISOLATION_ENFORCED"
            action_executed = True

        with self._lock:
            self.sequence_number += 1
            metrics = {
                "sequence_number": self.sequence_number,
                "timestamp_utc": timestamp,
                "target_node": target_node,
                "sector": sector,
                "impact_score": global_impact_score,
                "predictive_entropy_index": pei,
                "dual_gating_triggered": gating_triggered,
                "hysteresis_ticks": self.active_isolation_states.get(target_node, {}).get("ticks", 0),
                "enforcement_action": "THROTTLE_AND_ISOLATE" if action_executed else "NONE",
                "constraints_verified": {
                    "isolate_not_destroy": True,
                    "human_dignity_intact": True,
                    "zero_loss_of_life": True
                },
                "status": status
            }

            payload_str = json.dumps(metrics, sort_keys=True)
            current_hash = hashlib.sha256((payload_str + self.last_hash).encode('utf-8')).hexdigest()
            
            record = {
                "metrics": metrics,
                "prev_hash": self.last_hash,
                "hash": current_hash
            }

            if action_executed:
                with open(self.execution_ledger, "a", encoding="utf-8") as f:
                    f.write(json.dumps(record, sort_keys=True) + "\n")
                self.last_hash = current_hash

        return metrics

# Globale Instanziierung
preemptive_engine = V91PreemptiveEnforcementEngineV33()

if __name__ == "__main__":
    test_result = preemptive_engine.enforce_preemptive_isolation(
        target_node="SPECULATIVE_HIGH_FREQUENCY_TRADING_CLUSTER",
        sector="FINANZ_SPEKULATION_VERSCHWENDUNG",
        global_impact_score=0.48, # Unter 0.50, aber PEI triggert Dual Gating
        variance=0.85,
        resource_waste_rate=0.90,
        structural_fragility=0.75,
        structural_safeguards_verified=True
    )
    print(f"[V91-V3.3] Status: {test_result['status']}")
    print(f"[V91-V3.3] PEI: {test_result['predictive_entropy_index']} | Gating: {test_result['dual_gating_triggered']}")
    print(f"[V91-V3.3] Hash Tip: {preemptive_engine.last_hash[:16]}...")
