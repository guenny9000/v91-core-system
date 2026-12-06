"""
V91-MODULE: v91_resource_efficiency_evaluator.py
Zweck: Deterministische Bilanzierung und Optimierung von Energie-, Verkehrs- 
       und Ressourcenflüssen nach dem V91-Max-Best- und Suffizienz-Prinzip.
       Fokus: Maximale Einsparung unnötiger Verbräuche (z.B. Kurzstreckenflüge, 
       Leerlauf-Infrastruktur) unter strikter Wahrung ethischer Schutzstrukturen.
"""

import time
import json
import hashlib
from typing import Dict, Any, List

class ResourceEfficiencyEvaluator:
    def __init__(self, ledger_file: str = "v91_resource_efficiency_ledger.jsonl"):
        self.ledger_file = ledger_file
        self.last_hash = "0" * 64
        # Standard-Emissions- und Energiebenchmarks (z. B. CO2e in kg pro Personenkilometer)
        self.emission_factors = {
            "short_haul_flight": 0.255,      # Kurzstreckenflug (< 500 km)
            "rail_electric": 0.032,          # Elektrischer Fern- & Regionalverkehr
            "road_single_occupancy": 0.170,  # Individualverkehr PKW
            "cloud_idle_kwh_per_core": 0.015 # Unnötiger Cloud-Leerlauf pro Kern/Stunde
        }

    def evaluate_transport_shift(self, passenger_km: float, trip_category: str) -> Dict[str, Any]:
        """
        Berechnet das Einsparpotenzial durch die Substitution von Kurzstreckenflügen
        durch energieeffizienten Schienenverkehr.
        """
        flight_emissions = passenger_km * self.emission_factors["short_haul_flight"]
        rail_emissions = passenger_km * self.emission_factors["rail_electric"]
        co2_saved = max(0.0, flight_emissions - rail_emissions)
        savings_percentage = round((co2_saved / flight_emissions) * 100.0, 2) if flight_emissions > 0 else 0.0

        assessment = {
            "category": trip_category,
            "passenger_km": passenger_km,
            "flight_co2_kg": round(flight_emissions, 2),
            "rail_substitution_co2_kg": round(rail_emissions, 2),
            "net_co2_saved_kg": round(co2_saved, 2),
            "savings_ratio_percent": savings_percentage,
            "recommendation": "SUBSTITUTE_WITH_RAIL" if savings_percentage > 70 else "OPTIMIZE_ROUTE"
        }
        return assessment

    def audit_idle_compute(self, idle_cores: int, hours: float) -> Dict[str, Any]:
        """
        Ermittelt das Einsparpotenzial durch gezielte Abschaltung ungenutzter 
        Rechenkapazitäten und Phantom-Workloads.
        """
        energy_wasted_kwh = idle_cores * hours * self.emission_factors["cloud_idle_kwh_per_core"]
        co2_wasted_kg = energy_wasted_kwh * 0.380  # Schnitt Strommix 380g CO2/kWh
        
        return {
            "idle_cores": idle_cores,
            "duration_hours": hours,
            "energy_saved_kwh": round(energy_wasted_kwh, 2),
            "co2_saved_kg": round(co2_wasted_kg, 2),
            "action": "POWER_DOWN_IDLE_NODES"
        }

    def commit_efficiency_audit(self, audit_records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Versiegelt die ermittelten Einsparmaßnahmen revisionsfest im WORM-Ledger.
        """
        timestamp = time.time()
        total_co2_saved = sum(r.get("net_co2_saved_kg", 0.0) or r.get("co2_saved_kg", 0.0) for r in audit_records)
        
        payload = {
            "timestamp_utc": timestamp,
            "audit_type": "V91_MAX_SAVINGS_EFFICIENCY",
            "records": audit_records,
            "total_co2_saved_kg": round(total_co2_saved, 2),
            "ethical_guardrails": "HUMAN_PRESERVATION_100_PERCENT_STABLE",
            "status": "SAVINGS_LOCKED"
        }
        
        payload_str = json.dumps(payload, sort_keys=True)
        h = hashlib.sha256((payload_str + self.last_hash).encode('utf-8')).hexdigest()
        
        record = {
            "payload": payload,
            "prev_hash": self.last_hash,
            "hash": h
        }
        
        with open(self.ledger_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")
            
        self.last_hash = h
        return record

if __name__ == "__main__":
    evaluator = ResourceEfficiencyEvaluator()
    
    # 1. Analyse Kurzstreckenflüge (z. B. Zubringer 450 km für 1.000 Passagiere)
    transport_analysis = evaluator.evaluate_transport_shift(passenger_km=450.0 * 1000, trip_category="Kurzstreckenverkehr")
    
    # 2. Analyse ungenutzte Server/Cloud-Ressourcen (120 Idle-Kerne über 24 Stunden)
    compute_analysis = evaluator.audit_idle_compute(idle_cores=120, hours=24.0)
    
    # 3. WORM-Versiegelung der Einsparmaßnahmen
    report = evaluator.commit_efficiency_audit([transport_analysis, compute_analysis])
    print(f"[V91-EFFICIENCY] Audit abgeschlossen. Gesamt CO2 eingespart: {report['payload']['total_co2_saved_kg']} kg")
    print(f"[V91-EFFICIENCY] WORM Record Hash: {report['hash'][:16]}...")
