import time
import json
import hashlib
from typing import Dict, Any

class SyntheticCoherenceCollapseRunner:
    def __init__(self, node_id: str = "node-alpha-01", total_replicas: int = 4):
        self.node_id = node_id
        self.total_replicas = total_replicas
        # PBFT Fault tolerance: f = (N - 1) // 3
        self.f = (total_replicas - 1) // 3
        self.min_quorum = 2 * self.f + 1
        self.state_history = []
        self.current_state = "HEALTHY"
        self.current_ledger_hash = "0" * 64

    def commit_state(self, state_name: str, payload: Dict[str, Any]) -> str:
        record = {
            "timestamp": time.time(),
            "state": state_name,
            "payload": payload,
            "prev_hash": self.current_ledger_hash
        }
        h = hashlib.sha256(json.dumps(record, sort_keys=True).encode('utf-8')).hexdigest()
        record["hash"] = h
        self.state_history.append(record)
        self.current_ledger_hash = h
        return h

    def run_simulation(self) -> Dict[str, Any]:
        log = []
        log.append(f"[*] INITIALIZING L7 QUANTUM SIMULATION MODE // TARGET: {self.node_id}")
        
        # Initial Commit (T-1)
        h_t_minus_1 = self.commit_state("T-1_STEADY_STATE", {
            "baseline_cki": 0.98,
            "temperature_celsius": 38.5,
            "delta_t_ms": 0.02,
            "status": "NORMAL"
        })
        log.append(f"[L0] State T-1 persisted in WORM Ledger. Hash: {h_t_minus_1[:12]}...")

        # Schritt 1: Temporal Injektion (Omega Layer)
        log.append("[L7 OMEGA] Injecting simulated time warp: Delta_T = +500.0 ms")
        injected_delta_t = 500.0

        # Schritt 2: Sensor-Erfassung & CKI-Berechnung (L1 Reality)
        # CKI sinkt rapide mit steigendem Time Drift und simulierter thermischer Last
        temp_celsius = 54.2
        simulated_cki = max(0.05, 1.0 - (injected_delta_t / 600.0) - (temp_celsius / 200.0))
        simulated_cki = round(simulated_cki, 4)
        log.append(f"[L1 SENSOR] Telemetry captured: Temp={temp_celsius}C, Delta_T={injected_delta_t}ms => Calculated CKI={simulated_cki}")

        # Schritt 3: Anomaly & Evidence Generation (L2)
        anomaly_detected = False
        if injected_delta_t > 100.0 or simulated_cki < 0.20:
            anomaly_detected = True
            log.append("[L2 EVIDENCE] Anomaly Triggered: 'Temporal Integrity Breach' (Rule: Delta_T > 100ms & CKI < 0.20)")

        # Schritt 4: ConflictMatrix Policy Gating (L3/L4)
        competing_actions = ["rebalance_nodes", "isolate_node"]
        chosen_action = ""
        if simulated_cki < 0.20:
            chosen_action = "temporal_throttle"
            log.append(f"[L4 GATING] ConflictMatrix Resolution (CKI={simulated_cki} < 0.20): Overriding {competing_actions} -> Action: '{chosen_action}'")
        else:
            chosen_action = competing_actions[0]

        # Schritt 5: Federated PBFT Consensus Epoch (L5)
        log.append(f"[L5 FEDERATION] Initiating PBFT Epoch to validate '{chosen_action}' across {self.total_replicas} nodes...")
        # Simulierter Byzantine Fault / Partition: Nur 1 von 4 Knoten bestätigt
        positive_votes = 1
        log.append(f"[L5 PBFT] Quorum requirement: >= {self.min_quorum} valid signed votes (f={self.f}). Received votes: {positive_votes}/{self.total_replicas}")
        
        pbft_passed = positive_votes >= self.min_quorum
        if not pbft_passed:
            log.append("[L5 PBFT] QUORUM FAILURE: Replicas unreachable or divergent. Consensus rejected.")
            self.current_state = "QUARANTINED"
            log.append(f"[L5 STATE] Transitioning Node to: {self.current_state}")

            # Schritt 6: WORM Ledger Rollback (L6 Manifest)
            log.append(f"[L6 MANIFEST] Invoking state_rollback(T-1)...")
            # Letzten korrupten State verwerfen und State T-1 fixieren
            restored_state = self.state_history[0]
            rollback_commit_hash = self.commit_state("RECOVERED_ROLLBACK_T-1", {
                "restored_from": restored_state["hash"],
                "active_policy": "LOCAL_ISOLATION_HOLD",
                "resolved_cki": restored_state["payload"]["baseline_cki"]
            })
            log.append(f"[L6 WORM] Rollback completed. New Ledger Tip: {rollback_commit_hash[:12]}... (Pointer to T-1: {restored_state['hash'][:12]}...)")
            self.current_state = "RECOVERED_ISOLATED"

        return {
            "success": True,
            "final_state": self.current_state,
            "execution_log": log,
            "ledger_depth": len(self.state_history),
            "restored_snapshot_hash": self.state_history[0]["hash"]
        }

if __name__ == "__main__":
    runner = SyntheticCoherenceCollapseRunner()
    res = runner.run_simulation()
    for entry in res["execution_log"]:
        print(entry)
