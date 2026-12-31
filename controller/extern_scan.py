#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

EXTERN-SCAN: statisches Inventar ausgehender Netz-Rufstellen im
eigenen Code (Richtung EXTERN-AUS, Betreiber-Auftrag 04.12.2026:
"extern abschalten, was technisch moeglich"). STANDARD = OFFLINE:
Jede Datei mit Netz-Primitiven muss in EXTERN_REGISTRIERT mit Status
stehen, sonst fail-closed. Neue externe Rufstellen koennen so nicht
unbemerkt in den Kern wandern (REGISTRIERT != LEGITIMIERT).

GRENZEN (ehrlich):
- SCAN != ABSCHALTUNG: hier wird NICHTS abgeschaltet oder aufgerufen,
  nur verriegelt, dass der Bestand bekannte und registrierte
  Netz-Rufstellen hat (INVENTUR != EINGRIFF, UNKNOWN != PASS).
- REUSE: Muster von secret_scan/fiction_scan (CLI --path, exit
  0/1/2); keine zweite Scan-Philosophie.
- tests/ ist ausgeschlossen (je-Modul-Netz-Tests existieren dort),
  examples/ ist ausgeschlossen (NUR_BEISPIEL, kein Kern).
- REGISTRIERT != LEGITIMIERT: der Status dokumentiert, WARUM die
  Stelle existiert; er erteilt keine Erlaubnis fuer neue Abrufe.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

# Netz-Primitive (AUSGEHEND oder bindend):
# HTTP/Fetch: urlopen, urllib.request, http.client, requests, httpx
# Socket:     raw sockets (Server UND Client, daher registriert)
# Server:     http.server (Loopback, KEIN externer Abruf)
NETZ_PRIMITIVE = (
    "urllib.request",
    "urlopen(",
    "http.client",
    "import requests",
    "requests.get(",
    "requests.post(",
    "import httpx",
    "import socket",
    "socket.socket",
    "http.server",
)

# Registrierte Netz-Rufstellen im eigenen Baum (Stand 04.12.2026,
# je Datei live am main gemessen, nicht behauptet):
EXTERN_REGISTRIERT = {
    "controller/iea_stats_adapter.py": "OPT_IN_ENV_KEY",
    "controller/fao_stats_adapter.py": "OPT_IN_ENV_KEY",
    "controller/who_stats_adapter.py": "OPT_IN_ENV_KEY",
    "controller/entsoe_adapter.py": "OPT_IN_ENV_KEY",
    "controller/energy_charts_adapter.py": "OPT_IN_BETREIBER_LAUF",
    "controller/kern_bridge.py": "OPT_IN_FETCH",
    "controller/nachweis_check.py": "OPT_IN_INFO",
    "controller/alarm_delivery_adapter.py": "OPT_IN_AUTORISIERT",
    "controller/telemetry_server.py": "LOOPBACK_HTTP_SERVER",
    "controller/federation_transport.py": "VERBUND_OPT_IN",
    "controller/worker.py": "NUR_GETHOSTNAME",
    "controller/sd_notify_heartbeat.py": "AF_UNIX_LOCAL",
    "scripts/v91_emergency_supply.py": "OPT_IN_MANUELL",
    "controller/ein_knoten_foederations_drill.py": "LOOPBACK_DRILL_BETREIBER_FREIGABE_20261205",
    "controller/feed_reader_readonly.py": "OPT_IN_BETREIBER_LAUF",
}

# Diese Datei enthaelt die Primitive nur als Literal-Konstanten.
SELBST_AUSNAHME = "controller/extern_scan.py"

AUSSCHLUSS_VERZEICHNISSE = {"tests", "examples", ".git"}
PY_SUFFIX = ".py"


def _relative(posix_path: str, root: pathlib.Path) -> str:
    rel = pathlib.Path(posix_path).relative_to(root)
    return rel.as_posix()


def scan_tree(root: pathlib.Path, registry: dict | None = None) -> dict:
    """Inventiert Netz-Primitive im Baum; fail-closed Report."""
    reg = dict(EXTERN_REGISTRIERT) if registry is None else dict(registry)
    root = pathlib.Path(root)
    if not root.is_dir():
        return {"error": "pfad_ungueltig", "pfad": str(root),
                "findings": [], "checked_files": 0}
    findings: list[dict] = []
    checked = 0
    registrierte_aktiv = 0
    for pfad in sorted(root.rglob("*" + PY_SUFFIX)):
        rel = pfad.relative_to(root).as_posix()
        oberste = rel.split("/", 1)[0]
        if oberste in AUSSCHLUSS_VERZEICHNISSE:
            continue
        if rel == _relative(SELBST_AUSNAHME, pathlib.Path(".")):
            continue
        if rel == pathlib.Path(SELBST_AUSNAHME).as_posix():
            continue
        checked += 1
        try:
            text = pfad.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            findings.append({"datei": rel, "zeile": 0,
                             "primitiv": "UNLESBAR", "status": "FEHLER",
                             "hinweis": str(exc)[:120]})
            continue
        hits: list[str] = []
        for zeile_nr, zeile in enumerate(text.splitlines(), start=1):
            for prim in NETZ_PRIMITIVE:
                if prim in zeile:
                    hits.append(prim)
        if hits:
            status = reg.get(rel)
            if status is None:
                findings.append({
                    "datei": rel, "zeile": 0,
                    "primitiv": ",".join(sorted(set(hits))),
                    "status": "NICHT_REGISTRIERT",
                    "hinweis": "neue Netz-Rufstelle: registrieren "
                               "(Status) oder entfernen; REGISTRIERT "
                               "!= LEGITIMIERT",
                })
                reg.pop(rel, None)
            else:
                registrierte_aktiv += 1
                reg.pop(rel, None)
    # Stale Registry-Eintraege: registriert, aber im Baum keine Primitive
    for datei in sorted(reg):
        findings.append({
            "datei": datei, "zeile": 0, "primitiv": "-",
            "status": "REGISTRIERUNG_VERALTET",
            "hinweis": "kein Netz-Primitiv mehr im Baum: Registrierung "
                       "aufraeumen (ISOLATE_NOT_DESTROY der Datei, "
                       "nur der Eintrag ist veraltet)",
        })
    return {"checked_files": checked, "findings": findings,
            "registrierte_aktiv": registrierte_aktiv}


def scan_exit_code(report: dict) -> int:
    if "error" in report:
        return 2
    return 1 if report["findings"] else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="EXTERN-SCAN: Netz-Rufstellen-Inventur (fail-closed)")
    parser.add_argument("--path", default=".",
                        help="Wurzel des zu scannenden Baums")
    parser.add_argument("--json", action="store_true",
                        help="Report als JSON ausgeben")
    args = parser.parse_args(argv)
    report = scan_tree(pathlib.Path(args.path))
    if args.json:
        print(json.dumps(report, ensure_ascii=True, sort_keys=True))
    else:
        print("EXTERN-SCAN checked_files=%s findings=%s" % (
            report.get("checked_files", 0), len(report["findings"])))
        for f in report["findings"]:
            print("  %s [%s] %s" % (f["datei"], f["status"], f["primitiv"]))
        print("REGISTRIERT != LEGITIMIERT; SCAN != ABSCHALTUNG; "
              "UNKNOWN != PASS")
    return scan_exit_code(report)


if __name__ == "__main__":
    sys.exit(main([]))
