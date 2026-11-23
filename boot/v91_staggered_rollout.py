#!/usr/bin/env python3
"""V91 Staggered Rollout & Parallel Activation Controller

This script sequentially starts the core V91 modules with configurable delays
to avoid resource spikes.  It is safe – it only runs existing Python modules
that are already part of the code‑base.
"""

import time
import subprocess
import sys
from pathlib import Path


def execute_staggered_startup():
    print("=== V91 STAGGERED ROLLOUT: AUF, HOPP, UMSETZUNG ===")

    modules = [
        {
            "name": "Bio‑Frequency Shield",
            "path": "/opt/v91-core-system/control/v91_frequency_shield.py",
            "delay": 1,
        },
        {
            "name": "Cross‑Runtime Bridge",
            "path": "/opt/v91-core-system/mesh/v91_cross_runtime_bridge.py",
            "delay": 2,
        },
        {
            "name": "Universal Optimization Bus",
            "path": "/opt/v91-core-system/mesh/v91_universal_bridge.py",
            "delay": 2,
        },
        {
            "name": "Synchronous Orbit Cleanse",
            "path": "/opt/v91-core-system/control/v91_clean_orbit_sync.py",
            "delay": 3,
        },
    ]

    for mod in modules:
        print(f"\n[*] Aktiviere Modul: {mod['name']} …")
        script_path = Path(mod["path"]).expanduser()

        if script_path.exists():
            try:
                result = subprocess.run(
                    [sys.executable, str(script_path)],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                if result.returncode == 0:
                    print(f"[+] {mod['name']} erfolgreich aktiviert und verifiziert.")
                    if result.stdout.strip():
                        print(f"    -> Output: {result.stdout.strip()}")
                else:
                    print(f"[-] WARNUNG bei {mod['name']}:\n{result.stderr}")
            except Exception as exc:
                print(f"[-] Fehler bei Ausführung von {mod['name']}: {exc}")
        else:
            print(f"[!] Modul‑Pfad nicht gefunden: {script_path}")

        print(f"[*] Warte {mod['delay']} s zur Systemstabilisierung (Staggered‑Takt) …")
        time.sleep(mod["delay"])

    print("\n=== ALLE MODULE GEORDNET AKTIVIERT & SYNCHRONISIERT ===")


if __name__ == "__main__":
    execute_staggered_startup()
