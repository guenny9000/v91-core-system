"""
V91-MODULE: v91_metric_harmonizer.py
Zweck: L1 Reality Rohdaten deterministisch auf das L7 Kohärenz- & CKI-Schema abbilden,
       Injektion des Time Authority Offsets (Delta T) und Vorbereitung für WORM-Ledger.
"""

import time
import json
import hashlib
from typing import Dict, Any, Optional

class MetricHarmonizer:
    def __init__(self, time_authority_offset_ms: float = 0.0):
        self.time_authority_offset_ms = time_authority_offset_ms
        self.last_hash = "0" * 64

    def transform(self, raw_telemetry: Dict[str, Any]) -> Dict[str, Any]:
        """
        Nimmt L1-Rohdaten entgegen und erzeugt deterministisch den CKI-Index
        sowie die L7-Kohärenzmatrix.
        """
        cpu_usage = float(raw_telemetry.get("cpu_percent", 0.0))
        ram_usage = float(raw_telemetry.get("ram_percent", 0.0))
        temp_c = float(raw_telemetry.get("temperature_celsius", 35.0))
        energy_surplus = float(raw_telemetry.get("energy_surplus_watts", 100.0))
        
        # 1. Normierung der Last- & Temperaturfaktoren [0.0 bis 1.0]
        load_factor = (cpu_usage * 0.5 + ram_usage * 0.5) / 100.0
        thermal_penalty = max(0.0, (temp_c - 40.0) / 40.0)  # Strafe ab 40 Grad
        drift_penalty = min(1.0, abs(self.time_authority_offset_ms) / 500.0)
        
        # 2. CKI-Berechnung (Coherence Key Index)
        # Hoher Energieüberschuss stützt den CKI; hohe Last/Temp/Drift dämpfen ihn
        energy_bonus = min(0.2, max(0.0, energy_surplus / 1000.0))
        raw_cki = 1.0 - (load_factor * 0.3) - (thermal_penalty * 0.3) - (drift_penalty * 0.4) + energy_bonus
        cki = max(0.01, min(1.0, round(raw_cki, 4)))

        # 3. Kohärenz-Klassifikation
        if cki >= 0.80:
            coherence_status = "OPTIMAL_COHERENCE"
        elif cki >= 0.50:
            coherence_status = "NOMINAL_STABLE"
        elif cki >= 0.20:
            coherence_status = "DEGRADED_DAMPENED"
        else:
            coherence_status = "CRITICAL_DRIFT"

        timestamp_utc = time.time()
        
        harmonized_matrix = {
            "timestamp_utc": timestamp_utc,
            "time_authority_offset_ms": self.time_authority_offset_ms,
            "l1_telemetry": {
                "cpu_percent": cpu_usage,
                "ram_percent": ram_usage,
                "temperature_celsius": temp_c,
                "energy_surplus_watts": energy_surplus
            },
            "l7_coherence": {
                "cki_index": cki,
                "status": coherence_status,
                "load_factor": round(load_factor, 4),
                "thermal_penalty": round(thermal_penalty, 4),
                "drift_penalty": round(drift_penalty, 4)
            }
        }
        
        # Kryptografische Verkettung für WORM
        payload_str = json.dumps(harmonized_matrix, sort_keys=True)
        h = hashlib.sha256((payload_str + self.last_hash).encode('utf-8')).hexdigest()
        
        record = {
            "matrix": harmonized_matrix,
            "prev_hash": self.last_hash,
            "hash": h
        }
        self.last_hash = h
        return record

if __name__ == "__main__":
    harmonizer = MetricHarmonizer(time_authority_offset_ms=0.15)
    
    # Beispielhafter L1 Reality Datensatz
    sample_raw = {
        "cpu_percent": 18.4,
        "ram_percent": 42.1,
        "temperature_celsius": 39.0,
        "energy_surplus_watts": 240.0
    }
    
    result = harmonizer.transform(sample_raw)
    print(f"[V91-HARMONIZER] Status: {result['matrix']['l7_coherence']['status']}")
    print(f"[V91-HARMONIZER] CKI-Index: {result['matrix']['l7_coherence']['cki_index']}")
    print(f"[V91-HARMONIZER] WORM Record Hash: {result['hash'][:16]}...")
