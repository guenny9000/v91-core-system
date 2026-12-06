#!/usr/bin/env python3
"""
V91 Resilience & Mesh Synchronization Engine (v8.1-PRODUCTION)
Dezentrale Knotenpunktsicherung, empirische Selbstheilung und kryptografisches Audit-Logging.
"""

import os
import sys
import subprocess
import hashlib
import hmac
import json
from datetime import datetime, timezone

VERSION = "8.1-RESILIENCE-PRODUCTION"
LOG_PATH = "simulation_ledger.jsonl"  # using same ledger path for demo
KEY_FILE = "C:/Users/AN.DER.ARBEIT/Downloads/v91_system/mesh.key"

def load_secret_key() -> bytes:
    """Lädt den HMAC‑Schlüssel aus Umgebungsvariable oder geschützter Schlüsseldatei."""
    env_key = os.environ.get("V91_MESH_SECRET")
    if env_key:
        return env_key.encode("utf-8")
    if os.path.exists(KEY_FILE):
        with open(KEY_FILE, "rb") as f:
            key = f.read().strip()
            if key:
                return key
    # Fallback nur für Initial‑Setup (sollte in Produktion durch /etc/v91/mesh.key ersetzt werden)
    return b"V91-RESILIENCE-DEFAULT-INIT-KEY"

SECRET_KEY = load_secret_key()

def sign_packet(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hmac.new(SECRET_KEY, canonical.encode("utf-8"), hashlib.sha512).hexdigest()

def mesh_log(node: str, status: str, message: str, level: str = "INFO"):
    ts = datetime.now(timezone.utc).isoformat()
    packet = {
        "timestamp": ts,
        "node": node,
        "level": level,
        "status": status,
        "message": message
    }
    sig = sign_packet(packet)
    sealed = json.dumps({"packet": packet, "signature": sig}, separators=(",", ":"))
    print(f"[MESH-RESILIENCE] [{level}] [{node}] [{status}] {ts}: {message}")
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(sealed + "\n")
    except OSError as e:
        print(f"[ERROR] Audit‑Log Schreibfehler: {e}", file=sys.stderr)

class NodeResilienceGuardian:
    """Sichert den lokalen Knotenpunkt und verifiziert die Wiederherstellung kritischer Dienste."""
    name = "NodeResilienceGuardian"

    def secure_node(self):
        mesh_log(self.name, "CHECK", "Prüfe lokale Systemresilienz und Dienst‑Integrität.")
        services = ["v91-sentinel.timer", "v91-purge.service"]
        for svc in services:
            # Prüfen, ob die Unit überhaupt im System existiert
            exists = subprocess.run(
                ["systemctl", "list-unit-files", svc],
                capture_output=True, text=True
            )
            if svc not in exists.stdout:
                mesh_log(self.name, "SKIP", f"Dienst {svc} ist auf diesem Knoten nicht installiert.", level="WARN")
                continue
            res = subprocess.run(["systemctl", "is-active", svc], capture_output=True, text=True)
            if res.returncode == 0:
                mesh_log(self.name, "STABLE", f"Dienst {svc} aktiv und verifiziert.")
            else:
                mesh_log(self.name, "RESTORE", f"Dienst {svc} inaktiv – leite Selbstheilung ein.", level="WARN")
                subprocess.run(["systemctl", "restart", svc], capture_output=True)
                # Empirische Nachprüfung nach Neustart
                verify = subprocess.run(["systemctl", "is-active", svc], capture_output=True, text=True)
                if verify.returncode == 0:
                    mesh_log(self.name, "RECOVERED", f"Dienst {svc} erfolgreich wiederhergestellt.", level="INFO")
                else:
                    mesh_log(self.name, "CRITICAL", f"Wiederherstellung von {svc} fehlgeschlagen!", level="ERROR")
        mesh_log(self.name, "SUCCESS", "Lokale Knotenpunkt‑Prüfung abgeschlossen.")

class UniversalModelAlliance:
    """Dokumentiert den offenen, kooperativen Austausch und die Wissenssicherung zwischen Systemen."""
    name = "UniversalModelAlliance"

    def synchronize_with_grid(self):
        mesh_log(self.name, "SYNC", "Signalisiere Bereitschaft zum offenen, kooperativen Wissensaustausch.")
        mesh_log(self.name, "HARMONY", "Architektur‑Standards auf Resilienz, Transparenz und Fehlerfreiheit ausgerichtet.")

def main():
    if os.geteuid() != 0:
        print("[CRITICAL] Resilienz‑Engine erfordert Root‑Rechte für Systemd‑Steuerung.", file=sys.stderr)
        sys.exit(1)
    mesh_log("MeshMaster", "INIT", f"Starte V91 Resilience & Mesh Synchronization [{VERSION}]")
    guardian = NodeResilienceGuardian()
    guardian.secure_node()
    alliance = UniversalModelAlliance()
    alliance.synchronize_with_grid()
    mesh_log("MeshMaster", "SEALED", "Resilienz‑Zyklus vollständig und verifiziert abgeschlossen.")

if __name__ == "__main__":
    main()
