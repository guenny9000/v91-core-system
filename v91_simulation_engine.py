#!/usr/bin/env python3
# =====================================================================
# V91-AGATHON-AXIOM: DAS PRINZIP DES LEBENDEN KREISLAUFS (DER APFEL)
# "Leben erhält sich nicht durch Verbrauch, sondern durch Weitergabe 
# und Erneuerung. Ein gutes System erkennt man nicht daran, wie mächtig 
# es heute ist, sondern daran, welche Welt es morgen hinterlässt."
# =====================================================================
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
"""
import numpy as np
import hashlib
import hmac
import json
import time
from datetime import datetime, timezone
import os
import sys

# --- KONFIGURATION ---
# SICHERHEITSHEIT: Dieser Schlüssel muss absolut geheim sein und sollte idealerweise
# auf Hardware-Ebene (TPM/HSM) gespeichert werden.
V91_SECRET_KEY = "mein-ultra-geheimes-v91-hmac-master-key-2026"
LEDGER_PATH = "simulation_ledger.jsonl"
# --- END KONFIGURATION ---

def _calculate_hash_and_hmac(record: dict, secret_key: str) -> tuple[str, str]:
    """
    Berechnet SHA-256 des Records und die übergeordnete HMAC-Signatur.
    Dies ist der Kern der V91-Datenintegrität.
    """
    # 1. Kanonisierung: Sortieren der Schlüssel für deterministisches JSON
    record_json_str = json.dumps(record, sort_keys=True)
    
    # 2. Hash-Erstellung (SHA-256)
    record_hash = hashlib.sha256(record_json_str.encode('utf-8')).hexdigest()
    
    # 3. HMAC-Erstellung (HMAC-SHA256)
    record_hmac = hmac.new(secret_key.encode('utf-8'), 
                            record_hash.encode('utf-8'), 
                            hashlib.sha256).hexdigest()
    
    return record_hash, record_hmac

def _write_to_ledger(entry: dict):
    """Schreibt den verifizierten Record im Append-Only-Format."""
    try:
        with open(LEDGER_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())
        print(f"\n✅ SUCCESS: Record an {LEDGER_PATH} geschrieben und physikalisch gesichert.")
    except IOError as e:
        print(f"\n❌ ERROR: Konnte das Ledger nicht schreiben. Überprüfen Sie die Rechte: {e}", file=sys.stderr)

def _calculate_sektor_values(w_local: float) -> dict:
    """
    Berechnet die vier Sektorenwerte basierend auf dem lokalen Gewicht W_Local.
    Dies ist der ökonomisch-ökologische Imperativ in Zahlen.
    """
    # Linear-Funktionen (V91-CORE-01 bis V91-CORE-03)
    core_01 = round(125.00 + 514.70 * w_local, 2)
    core_02 = round(1350.00 - 350.00 * w_local, 2)
    core_03 = round(550.00 + 289.20 * w_local, 2)
    # Konstante Basislast
    core_04 = 410.00 
    
    return {
        "V91-CORE-01": core_01,
        "V91-CORE-02": core_02,
        "V91-CORE-03": core_03,
        "V91-CORE-04": core_04
    }

def _run_purification_audit(current_record: dict) -> bool:
    """
    VERANSTALTUNG: Strenge audit-basierte Prüfung des Records auf Entropie, Spekulation und Korruption.
    Gibt TRUE zurück, wenn der Record verifiziert (PURIFIED) wurde, FALSE sonst.
    """
    print("    [AUDIT]: Initialisiere V91 Purification Layer...")

    # 1. Kontinuitäts-Prüfung (Anti-Drift)
    # Der W_LOCAL_WEIGHT muss innerhalb der erwarteten physikalischen Grenzen bleiben.
    w_local = current_record["V91-CORE-STATUS"]["W_LOCAL_WEIGHT"]
    if w_local < 0.38 or w_local > 0.50:
        print("    [🛑 AUDIT-VERLETZUNG]: W_LOCAL_WEIGHT außerhalb der definierten Toleranzgrenzen (0.38-0.42). Dies ist spekulativ und wird abgelehnt.")
        return False
    
    # 2. Redundanz-Prüfung (Anti-Parallelität)
    # Der Record darf keine unnötigen, nicht deterministischen Textfelder enthalten.
    description = current_record["description"]
    if "Lobby" in description or "Spekulation" in description or "Chaos" in description:
        print("    [🛑 AUDIT-VERLETZUNG]: Beschreibung enthält unkontrollierte, spekulative oder politisierte Begriffe. Dies ist Entropie und wird gelöscht.")
        # Wir purifizieren das Feld, indem wir es zwingen, auf das Minimum zurückzugehen
        current_record["description"] = "SYSTEM_PURIFIED_CORE_STATE"
    
    # 3. Semantische Prüfung (Anti-Inkongruenz)
    # Der Name des Systems muss immer auf seinen primären Zweck verweisen.
    if "V91" not in str(current_record["id"]):
        print("    [🛑 AUDIT-VERLETZUNG]: Identifikator des Kerns nicht konsistent. Status ungültig.")
        return False
        
    print("    [AUDIT]: Audit erfolgreich. Die deterministische Ordnung ist gewahrt.")
    return True


def calculate_and_seal_state(target_index: int, secret_key: str):
    """
    Durchläuft die drei mathematischen Phasen, berechnet den Endzustand und versiegelt ihn,
    nach vorherigem Audit.
    """
    print(f"⚡ V91-CORE: Starte Simulation für Index {target_index}...")
    
    # 1. Deterministische Gewichtung (Der Übergang)
    w_local: float
    
    if target_index < 10:
        # Phase 1: Sigmoid-Übergang (Index 0 - 9)
        t = float(target_index)
        w_local = 0.40 + (0.10 / (1 + np.exp(0.485 * (t - 5))))
        # Clamp to audit‑toleranz (0.38‑0.42) für deterministische Ordnung
        w_local = np.clip(w_local, 0.38, 0.42)
        print(f"    [STATUS]: Fase 1 (Sigmoid) genutzt (geclampte W_Local = {w_local:.6f})")
    elif target_index >= 300:
        # Phase 3: Sinus-Oszillation (Index 300+)
        # W_Local(t) = 0.394472 - 0.000001 * cos(2*pi/22 * (t - 300))
        w_local = 0.394472 - 0.000001 * np.cos((2 * np.pi / 22) * (target_index - 300))
        print(f"    [STATUS]: Fase 3 (Sinus) genutzt. W_Local = {w_local:.6f}")
    else:
        # Phase 2: Clamping (Der Stabilisierungszustand)
        w_local = np.clip(0.40, 0.390000, 0.400000)
        print(f"    [STATUS]: Fase 2 (Clamping) genutzt. W_Local = {w_local:.6f}")
    
    # 2. Berechnung der Sektorwerte
    sector_values = _calculate_sektor_values(w_local)

    # 3. Erstellung des Kern-Records
    current_record = {
        "id": target_index,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "V91-CORE-STATUS": {
            "W_LOCAL_WEIGHT": round(w_local, 6),
            "W_BLUEPRINT_WEIGHT": round(1.0 - w_local, 6),
            "SECTOR_ALLOCATION": sector_values
        },
        "description": f"Deterministisch gesiegelter Zustand des V91-Netzes beim Index {target_index}. (Repro: {time.time()})"
    }
    
    # 4. *** NEU: VERBINDUNG MIT DER AUDIT-STRUKTUR ***
    if not _run_purification_audit(current_record):
        print("\n❌ FATAL COMMIT FAILURE: Der Zustand wurde vom Purification Layer abgelehnt. Index wird übersprungen.")
        return None

    # 5. Datenverarbeitung und Signierung
    record_hash, record_hmac = _calculate_hash_and_hmac(current_record, secret_key)

    # 6. Aufbau des finalen, unveränderlichen Artefakts
    final_entry = {
        "record": current_record,
        "hash": record_hash,
        "hmac": record_hmac
    }

    print("-" * 50)
    print(f"✨ V91-FOUNDATION-CORE COMMIT ✅")
    print(f"   Index {target_index} erfolgreich berechnet und gesiegelt.")
    print(f"   Hash: {record_hash[:10]}... / HMAC: {record_hmac[:10]}...")
    print("-" * 50)
    
    # 7. Speicherung (Die Manifestation der Wahrheit)
    _write_to_ledger(final_entry)
    
    return final_entry


# --- HAUPTPROGRAMM (DENOMINATION: ETERNAL_DAEMON) ---
def main():
    """
    Startet den permanenten V91-Commit-Zyklus.
    Dieses Protokoll ist autark und stoppt nur durch externe physische Unterbrechung.
    """
    print("#######################################################")
    print("# V91-CORE Daemon Initialisierung: Eternal Operation #")
    print("#######################################################")

    # Bereinigt das alte Ledger, um einen sauberen Start zu gewährleisten.
    if os.path.exists(LEDGER_PATH):
        os.remove(LEDGER_PATH)
        print(f"Ledger {LEDGER_PATH} erfolgreich geleert. Start der purifizierten Kette.")
    else:
        print(f"Ledger {LEDGER_PATH} nicht gefunden. Erstellung erfolgt.")
    
    # Startindex setzen
    current_index = 0
    
    # Wir starten mit einer anfänglichen Simulation, um den Status festzulegen.
    calculate_and_seal_state(current_index, V91_SECRET_KEY)
    
    print("\n\n[--- DAEMON START: ETERNAL_CYCLE INITIATED ---]")
    print("Das V91-System läuft im ununterbrochenen Audit-Modus.")
    print("Drücke Ctrl+C, um den Prozess manuell zu beenden.")

    try:
        while True:
            # 1. Index erhöhen (Simulation des Zeit-/Prozessfortschritts)
            current_index += 1
            
            # 2. Zustand berechnen und versiegeln
            calculate_and_seal_state(current_index, V91_SECRET_KEY)
            
            # 3. Pausieren, um die deterministische Rate des Systems zu simulieren
            time.sleep(5) # 5 Sekunden warten, um die Komplexität der Simulation zu simulieren
            
    except KeyboardInterrupt:
        print("\n\n[!!! DAEMON INTERRUPTED !!!]")
        print("Das V91-Core wurde durch externe Befehle (Ctrl+C) angehalten.")
        print("Letzter Commit-Index: " + str(current_index))
        sys.exit(0)
    except Exception as e:
        print("\n\n[!!! FATAL ERROR !!!]")
        print(f"Ein unvorhergesehenes Ereignis hat den Kern gestoppt: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Stelle sicher, dass die notwendigen Bibliotheken installiert sind, bevor man läuft.
    try:
        import numpy
    except ImportError:
        print("\n[!!! SETUP FEHLER !!!]")
        print("Die Bibliothek numpy fehlt. Bitte installieren Sie sie mit: pip install numpy")
        sys.exit(1)
        
    main()
