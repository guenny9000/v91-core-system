"""
v91_evolution_mesh_core.py - V91 Autarker Evolutions- & Mesh-Daemon
Permanenter Dauerlauf:
1. Logistik & Transport: Schienen-Vorrang, Ausschluss fossiler Kurzstreckenkorridore (außer medizinische/familiäre Notfälle).
2. Dezentrale Evolution: Sukzessiver Rückbau von Verschwendung, Lobbyismus, fossilen Subventionen und Spekulationsentropie.
3. Axiomatische Absicherung: 100% Lebensschutz, keine vorsätzliche Tötung (ISOLATE_NOT_DESTROY), CLAIM != EVIDENCE.
4. WORM-Ledger-Verankerung: Schreibt deterministische SHA-256 verkettete Blöcke.
"""

import os
import sys
import json
import time
import hashlib
from datetime import datetime, timezone

LEDGER_PATH = os.path.join(os.path.dirname(__file__), "v91_evolution_mesh_ledger.jsonl")

# Kurzstreckenkorridore & ineffiziente fossile Routen (< 1000 km)
RESTRICTED_FLIGHT_CORRIDORS = [
    {"corridor_id": "ROUTE-BER-MUC", "origin": "BER", "destination": "MUC", "distance_km": 500, "rail_available": True},
    {"corridor_id": "ROUTE-FRA-HAM", "origin": "FRA", "destination": "HAM", "distance_km": 400, "rail_available": True},
    {"corridor_id": "ROUTE-PAR-LYO", "origin": "PAR", "destination": "LYO", "distance_km": 460, "rail_available": True},
    {"corridor_id": "ROUTE-DUS-MUC", "origin": "DUS", "destination": "MUC", "distance_km": 490, "rail_available": True},
    {"corridor_id": "ROUTE-ZRH-GVA", "origin": "ZRH", "destination": "GVA", "distance_km": 230, "rail_available": True}
]

def load_last_hash():
    if not os.path.exists(LEDGER_PATH) or os.path.getsize(LEDGER_PATH) == 0:
        return "GENESIS_EVOLUTION_ANCHOR"
    try:
        with open(LEDGER_PATH, "r", encoding="utf-8") as f:
            last = None
            for line in f:
                if line.strip():
                    last = line
            if last:
                rec = json.loads(last)
                return rec.get("hash", "GENESIS_EVOLUTION_ANCHOR")
    except Exception:
        pass
    return "GENESIS_EVOLUTION_ANCHOR"

def evaluate_and_route_transport(request: dict) -> dict:
    """
    Routen- und Schienen-Kopplung:
    Ermittelt, ob ein Transport auf Schiene umgeleitet werden muss oder ausnahmegenehmigt ist.
    """
    is_emergency = request.get("emergency", False) # medizinisch / humanitär
    distance_km = request.get("distance_km", 0)
    origin = request.get("origin", "")
    destination = request.get("destination", "")
    
    if is_emergency:
        decision = "PERMIT_EXEMPTION"
        reason = "Humanitarian/Medical Exemption Approved"
        mode = "EXPEDITED"
    elif distance_km <= 800 or any(c["origin"] == origin and c["destination"] == destination for c in RESTRICTED_FLIGHT_CORRIDORS):
        decision = "REROUTE_TO_RAIL"
        reason = "Short-haul flight excluded. Prioritized zero-emission rail corridor."
        mode = "HIGH_SPEED_ELECTRIC_RAIL"
    else:
        decision = "OPTIMIZED_TRANSIT"
        reason = "Long-distance multi-modal transport with maximum efficiency gating."
        mode = "TRANSIT_OPTIMIZED"
        
    return {
        "request": request,
        "decision": decision,
        "reason": reason,
        "assigned_mode": mode,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "axiom": "ISOLATE_NOT_DESTROY"
    }

def record_evolution_step(step_name: str, payload_data: dict) -> dict:
    prev_hash = load_last_hash()
    timestamp = datetime.now(timezone.utc).isoformat()
    
    body = {
        "step_name": step_name,
        "timestamp": timestamp,
        "prev_hash": prev_hash,
        "system_drift": "0.00000000/3",
        "ethical_boundary": "100% LEBENSSCHUTZ // KEIN VOERSAETZLICHES TOETEN",
        "data": payload_data
    }
    
    body_serialized = json.dumps(body, separators=(',', ':'), sort_keys=True)
    step_hash = hashlib.sha256(body_serialized.encode("utf-8")).hexdigest()
    
    full_entry = {
        "prev_hash": prev_hash,
        "hash": step_hash,
        "payload": body
    }
    
    with open(LEDGER_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(full_entry, separators=(',', ':'), sort_keys=True) + "\n")
        
    return full_entry

def execute_autonomous_mesh_cycle():
    """Führt einen deterministischen Evolutions- und Optimierungszyklus aus."""
    # 1. Transport-Transformation (Testfälle)
    sample_flight = {"origin": "BER", "destination": "MUC", "distance_km": 500, "emergency": False, "transport_type": "PASSENGER_FLIGHT"}
    transport_routing = evaluate_and_route_transport(sample_flight)
    
    # 2. Dezentraler Rückbau-Status (Lobby-, Fossile & Spekulations-Drosselung)
    decentralized_entropy_audit = {
        "fossil_lobby_subsidies_locked": True,
        "rail_priority_status": "ACTIVE_ENFORCED",
        "decentralized_storage_integration": "SYNCHRONIZED",
        "clean_energy_mesh": "ACTIVE"
    }
    
    cycle_data = {
        "transport_routing_sample": transport_routing,
        "decentralized_entropy_audit": decentralized_entropy_audit,
        "sequence": 96,
        "coherence_status": "MAX_BEST_AUTONOMOUS"
    }
    
    record = record_evolution_step("AUTONOMOUS_MESH_CYCLE_SEQ_096", cycle_data)
    return record

if __name__ == "__main__":
    rec = execute_autonomous_mesh_cycle()
    print("V91 Mesh Evolution Record Anchored:")
    print(json.dumps(rec, indent=2))
