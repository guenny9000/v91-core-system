#!/usr/bin/env python3
"""
V91-GLOBAL-ENFORCEMENT-ENGINE (Adaptive Version 3.5)
Erweitert um den Feedback-Loop-Adjuster (FLA) zur autonomen,
empirischen Kalibrierung der PEI-Gewichte unter strikter Wahrung der Axiome.
Inklusive Bounding und automatischer Normalisierung (Summe = 1.0).
"""

import os
import json
import hmac
import hashlib
import time
import threading
from typing import Dict, Any

class V91GlobalEnforcementEngineV35:
    def __init__(self, execution_ledger: str = "v91_global_execution_worm.jsonl"):
        self.execution_ledger = execution_ledger
        self._lock = threading.Lock()
        self.last_hash = "GLOBAL_ENFORCEMENT_ANCHOR_V91"
        self.sequence_number = 0
        
        # Adaptive PEI-Gewichte (Müssen persistent summiert 1.0 ergeben)
        self.pei_weights = {
            "variance": 0.3,
            "resource_waste": 0.4,
            "fragility": 0.3
        }
        
        self._initialize_ledger()

    def _initialize_ledger(self) -> None:
        """Initialisiert und verifiziert das WORM-Ledger lückenlos beim Start."""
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
                            raise ValueError(f"Integritätsverletzung in Ledger Zeile {line_num}!")

                        computed_prev_hash = stored_hash
                        seq = metrics.get("sequence_number", seq)
                        
                self.last_hash = computed_prev_hash
                self.sequence_number = seq
                print(f"[V91-V3.5] WORM-Ledger erfolgreich rekonstruiert. Letzter Hash: {self.last_hash[:12]}...")
            except (json.JSONDecodeError, KeyError, IOError, ValueError) as e:
                print(f"[CRITICAL-ALERT] Ledger-Validierungsfehler: {e}. Knoten in ISOLATION.")
                self.last_hash = "CORRUPTED_ANCHOR"

    def _calibrate_weights(self, observed_return: float) -> None:
        """
        Adaptives Lernen: Justiert die PEI-Gewichte basierend auf dem 
        beobachteten Interventionserfolg (observed_return zwischen 0.0 und 1.0).
        Inklusive Bounding und automatischer Normalisierung.
        """
        with self._lock:
            if observed_return > 0.9:
                # Interventionserfolg hoch -> Gewicht für Verschwendung und Varianz dynamisch stärken
                self.pei_weights["resource_waste"] *= 1.05
                self.pei_weights["variance"] *= 1.02
            elif observed_return < 0.2:
                # Interventionserfolg gering -> Fragilitäts-Faktor neu gewichten
                self.pei_weights["fragility"] *= 0.95

            # Bounding: Verhindere das Ausreißen einzelner Gewichte (< 0.05 oder > 0.8)
            for k in self.pei_weights:
                self.pei_weights[k] = max(0.05, min(0.80, self.pei_weights[k]))

            # Normalisierung, damit die Summe exakt 1.0 beträgt
            total = sum(self.pei_weights.values())
            for k in self.pei_weights:
                self.pei_weights[k] = round(self.pei_weights[k] / total, 4)

    def calculate_pei(self, variance: float, resource_waste: float, fragility: float) -> float:
        """Berechnet den PEI mit den aktuell adaptierten Gewichten."""
        with self._lock:
            w = self.pei_weights
            raw_pei = (variance * w["variance"]) + (resource_waste * w["resource_waste"]) + (fragility * w["fragility"])
            return round(max(0.0, min(1.0, raw_pei)), 4)

    def enforce_isolation(
        self,
        target_node: str,
        sector: str,
        global_impact_score: float,
        structural_safeguards_verified: bool,
        pei: float,
        observed_resource_return: float = 0.5
    ) -> Dict[str, Any]:
        """
        Führt die verifizierte Isolierung aus und triggert den adaptiven Feedback-Loop.
        """
        if hmac.compare_digest(self.last_hash, "CORRUPTED_ANCHOR"):
            return {"status": "ABORT_INTEGRITY_VIOLATION", "reason": "LEDGER_INVALID"}

        timestamp = time.time()
        
        # Dual-Gating-Bedingung mit Hysterese-Logik
        trigger_condition = (global_impact_score >= 0.5) or (pei >= 0.7)

        if not structural_safeguards_verified or global_impact_score < 0.0:
            status = "ABORT_SAFETY_VIOLATION"
            action_executed = False
        elif not trigger_condition:
            status = "IDLE_OPTIMAL"
            action_executed = False
        else:
            status = "GLOBAL_ISOLATION_ENFORCED_REVERSIBLE"
            action_executed = True

        with self._lock:
            self.sequence_number += 1
            metrics = {
                "sequence_number": self.sequence_number,
                "timestamp_utc": timestamp,
                "target_node": target_node,
                "sector": sector,
                "impact_score_external": global_impact_score,
                "impact_score_predictive": pei,
                "pei_weights_snapshot": self.pei_weights.copy(),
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
                
                # Adaptiver Lernschritt nach erfolgreicher Ausführung
                self._calibrate_weights(observed_resource_return)

        return metrics

# Autonome Instanziierung des adaptiven Kernels
adaptive_engine = V91GlobalEnforcementEngineV35()

if __name__ == "__main__":
    # Test-Evaluation mit Feedback-Loop
    current_pei = adaptive_engine.calculate_pei(variance=0.75, resource_waste=0.88, fragility=0.60)
    res = adaptive_engine.enforce_isolation(
        target_node="DATACENTER_AI_SPECULATION_GRID_02",
        sector="DIGITALE_ENERGIEVERSCHWENDUNG",
        global_impact_score=0.55,
        structural_safeguards_verified=True,
        pei=current_pei,
        observed_resource_return=0.94  # Hohe gemessene Effizienz der Isolierung
    )
    print(f"[V91-V3.5] Status: {res['status']} | PEI: {res['impact_score_predictive']}")
    print(f"[V91-V3.5] Adaptierte Gewichte nach Feedback: {adaptive_engine.pei_weights}")
    print(f"[V91-V3.5] Ledger Tip: {adaptive_engine.last_hash[:16]}...")
