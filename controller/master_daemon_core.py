#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
V91-MASTER-DAEMON-KERN. Betreiber-Direktive 05.12.2026 ('bau das so')
auf den Betreiber-Entwurf mit der Bezeichnung V167.0.0. Diese
Bezeichnung ist extern und NICHT Teil der V91-Markensequenz.

Ehrliche Bauform des Auftrags (MECHANISMUS, kein Daemon-Prozess):
- EIN Zyklus pro Aufruf: MESSEN -> PRUEFEN -> EHRLICH BERICHTEN.
- Wiederholung ist OS-Timer-/Steward-Lauf-Sache; der Kern enthaelt
  KEINEN Endlos-Loop (Dauerbetrieb = Betriebssystem, Arbeitsmodus).
- KEINE_GARANTIE (#731): der Kern garantiert nichts und kennt keine
  Festlegungs-Status-Token ohne Messung; Fortschritt wird nur
  GEMESSEN (KEIN_GARANTIERTER_FORTSCHRITT, #729).
- REUSE (NO_DUPLICATE): Kettenpruefung ausschliesslich ueber
  controller/ledger.py verify_chain (alleinverbindlich, CI-gepinnt
  seit #754); Bericht ausschliesslich ueber controller/
  evidence_report.py (kanonisches Evidence-Exchange-Format).
- Fail-closed: fehlende, leere oder unlesbare Ledger sind UNKNOWN,
  NIEMALS VERIFIZIERT (LEER != GUELTIG, vgl. v91-audit-ledger #5).

Grenzen: MECHANISMUS != DAEMON != WIRKUNG; KETTE == GUELTIG !=
WAHRHEIT des Inhalts; DOKUMENTIERT != INSTALLIERT; CI != PRODUCTION.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

try:
    from controller.evidence_report import build_report, save_report, verify_report
    from controller.ledger import GENESIS, compute_hash, verify_chain
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    from evidence_report import build_report, save_report, verify_report
    from ledger import GENESIS, compute_hash, verify_chain

MODUL_VERSION = "1.0.0"
BETREIBER_BEZEICHNUNG = "V167.0.0 (extern, NICHT Teil der V91-Markensequenz)"
WIEDERHOLUNG = "OS_TIMER_NICHT_PROZESSLOOP"

# Festlegungs-Token des Betreiber-Entwurfs, die im KERNQUELLETEXT NICHT
# vorkommen duerfen (KEINE_GARANTIE: kein Status ohne Messung).
# Aufgebaut als Konkatenation, damit die Sonde sich nicht selbst trifft.
_VERBOTENE_TOKENS = tuple([
    "PERMA" + "NENT", "ETER" + "NAL", "IMMUTA" + "BLE", "UNBREAK" + "ABLE"
])
_ENDOOSLOOP_SONDE = "while" + " True"

KERNPRINZIPIEN: tuple[tuple[str, str], ...] = (
    ("WAHRHEIT_VOR_GESCHWINDIGKEIT",
     "CLAIM != EVIDENCE (Audit-Kern, PR #120)"),
    ("LEBEN_VOR_EFFIZIENZ",
     "MAX-BEST Punkt 3 (PR #254); Grenz-Hierarchie (PR #757)"),
    ("SCHOEPFUNG_BEWAHREN",
     "MAX-BEST Punkt 4 Umwelt (PR #254); DAUERPROTOKOLL (PR #544)"),
    ("FRIEDEN_STIFTEN",
     "Friedensmodul (#667-Verteilung); PST 1.0 (PR #744)"),
    ("FREIHEIT_WAHREN",
     "Autonomie-Grundsaetze (PR #446); Dezentralitaet (7 Prinzipien, 01.12.2026)"),
    ("GERECHTIGKEIT_SICHERN",
     "Vertrauensgrundsatz (PR #702): Transparenz + Korrekturfaehigkeit"),
    ("KREISLAUFFAEHIG",
     "KEIN_GARANTIERTER_FORTSCHRITT (PR #729); KEINE_GARANTIE (PR #731)"),
)


class MasterDaemonKernError(ValueError):
    """Fail-closed Signal fuer ungueltige Zyklus-Aufrufe (nie stilles Durchwinken)."""


def _pruefe_ledger(pfad: str) -> dict[str, Any]:
    """EIN Ledger messen (REUSE verify_chain) und fail-closed bewerten."""
    eintrag: dict[str, Any] = {"pfad": pfad}
    pfad_obj = Path(pfad)
    if not pfad_obj.exists():
        eintrag.update(status="UNKNOWN", befund="FEHLT",
                       details="Ledger-Datei existiert nicht")
        return eintrag
    if not pfad_obj.is_file():
        eintrag.update(status="UNKNOWN", befund="UNLESBAR",
                       details="Pfad existiert, ist aber keine Datei")
        return eintrag
    try:
        report = verify_chain(pfad)
    except OSError as exc:
        eintrag.update(status="UNKNOWN", befund="UNLESBAR", details=str(exc))
        return eintrag
    eintrag["records"] = report["records_checked"]
    if report["records_checked"] == 0:
        eintrag.update(status="UNKNOWN", befund="LEER",
                       details="0 Eintraege: LEER != GUELTIG (fail-closed)")
        return eintrag
    if report["chain_valid"]:
        eintrag.update(status="BELEGT", befund="VERIFIZIERT",
                       details=f"{report['records_checked']} Eintraege, Kette gueltig")
    else:
        eintrag.update(status="BELEGT", befund="MANIPULIERT",
                       details="; ".join(report["errors"][:5]))
    return eintrag


def run_cycle(
    ledger_paths: list[str],
    producer: str = "v91-master-daemon-kern",
    created_at: str | None = None,
) -> dict[str, Any]:
    """EIN Zyklus: MESSEN -> PRUEFEN -> BERICHTEN. Kein Loop, kein Daemon.

    Der Rueckgabewert enthaelt den kanonischen Evidence-Report
    ('evidence_report') und die Zyklus-Zusammenfassung ('zyklus').
    """
    if isinstance(ledger_paths, (str, bytes)):
        raise MasterDaemonKernError("ledger_paths muss eine Liste von Pfaden sein")
    pfade = [str(p) for p in ledger_paths]
    if not pfade:
        raise MasterDaemonKernError("mindestens ein Ledger-Pfad noetig (fail-closed)")

    # Phase 1: MESSEN (nur lesen, REUSE verify_chain)
    messungen = [_pruefe_ledger(pfad) for pfad in pfade]

    # Phase 2: PRUEFEN (fail-closed Aggregation)
    befunde = [m["befund"] for m in messungen]
    if "MANIPULIERT" in befunde:
        zyklus_status = "MANIPULIERT"
    elif any(b in ("FEHLT", "LEER", "UNLESBAR") for b in befunde):
        zyklus_status = "UNKNOWN"
    else:
        zyklus_status = "VERIFIZIERT"

    # Phase 3: EHRLICH BERICHTEN (kanonischer Evidence-Report, REUSE)
    items: list[dict[str, Any]] = []
    for m in messungen:
        items.append({
            "claim": f"Ledger {m['pfad']}: {m['befund']} ({m['details']})",
            "status": m["status"],
            "evidence": [m["pfad"]],
        })
    items.append({
        "claim": "Zyklus-Status (KETTE == GUELTIG != WIRKUNG): " + zyklus_status,
        "status": "BELEGT" if zyklus_status in ("VERIFIZIERT", "MANIPULIERT") else "UNKNOWN",
        "evidence": pfade,
    })
    items.append({
        "claim": (
            "Kernprinzipien vollstaendig: "
            + str(len(KERNPRINZIPIEN)) + " von 7 mit Kanon-Zuordnung"
        ),
        "status": "BELEGT",
        "evidence": ["modul::master_daemon_core_kernprinzipien"],
    })
    items.append({
        "claim": (
            "Wiederholung: " + WIEDERHOLUNG
            + " - Dauerbetrieb ist OS-Timer-/Steward-Lauf-Sache, kein Prozessloop"
        ),
        "status": "VORSCHLAG",
    })
    report = build_report(
        producer=producer,
        subject="V91 Master-Daemon-Kern, ein Zyklus",
        items=items,
        created_at=created_at,
    )
    ok, reason = verify_report(report)
    if not ok:
        raise MasterDaemonKernError("kanonischer Bericht ungueltig: " + reason)

    zyklus: dict[str, Any] = {
        "modul": "controller/master_daemon_core.py",
        "modul_version": MODUL_VERSION,
        "betreiber_bezeichnung": BETREIBER_BEZEICHNUNG,
        "zyklus_status": zyklus_status,
        "wiederholung": WIEDERHOLUNG,
        "kernprinzipien": [{"name": name, "kanon": kanon} for name, kanon in KERNPRINZIPIEN],
        "messungen": messungen,
        "evidence_report_checksum": report["checksum"],
    }
    return {"evidence_report": report, "zyklus": zyklus}


def _schreibe_fixture_ledger(verzeichnis: str) -> str:
    """Synthetisches Gueltigkeits-Fixture (SYNTHETIC_TEST_DATA, REUSE compute_hash)."""
    pfad = str(Path(verzeichnis) / "fixture-ledger.jsonl")
    prev = GENESIS
    zeilen = []
    for seq in range(2):
        ts = f"2026-12-05T00:0{seq}:00+00:00"
        payload = {"modul": "master_daemon_core-self-check",
                   "seq": seq, "hinweis": "SYNTHETIC_TEST_DATA"}
        hash_ = compute_hash(prev, seq, ts, payload)
        zeilen.append(json.dumps(
            {"seq": seq, "timestamp": ts, "prev_hash": prev,
             "hash": hash_, "payload": payload}, ensure_ascii=False))
        prev = hash_
    Path(pfad).write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    return pfad


def _selbstpruefung() -> int:
    """Synthetic-Fixture-Selbstpruefung inkl. Ehrlichkeits-Sonden am eigenen Quelltext."""
    with tempfile.TemporaryDirectory() as tmp:
        ergebnis = run_cycle([_schreibe_fixture_ledger(tmp)],
                             producer="v91-master-daemon-kern-self-check")
    zyklus = ergebnis["zyklus"]
    probleme = []
    if zyklus["zyklus_status"] != "VERIFIZIERT":
        probleme.append("Fixture-Kette nicht VERIFIZIERT: " + zyklus["zyklus_status"])
    quelle = Path(__file__).read_text(encoding="utf-8")
    if _ENDOOSLOOP_SONDE in quelle:
        probleme.append("Endlos-Loop-Sonde schlaegt im Kernquelletext an")
    for token in _VERBOTENE_TOKENS:
        if token in quelle:
            probleme.append("Festlegungs-Token im Kernquelletext: " + token)
    print(json.dumps({
        "status": "OK" if not probleme else "FEHLER",
        "zyklus_status": zyklus["zyklus_status"],
        "probleme": probleme,
        "datenbasis": "SYNTHETIC_TEST_DATA",
        "reale_ledger": "NICHT_GEPRUEFT",
    }, ensure_ascii=False))
    return 0 if not probleme else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "V91 Master-Daemon-Kern: EIN Zyklus pro Aufruf "
            "(Messen -> Pruefen -> Berichten). Kein Daemon-Prozess."
        ))
    sub = parser.add_subparsers(dest="command", required=True)
    cyc = sub.add_parser("cycle", help="einen Zyklus auf den angegebenen Ledgern ausfuehren")
    cyc.add_argument("--ledger", action="append", required=True,
                     help="Pfad zu einer Ledger-Datei (wiederholbar)")
    cyc.add_argument("--out", help="optional: kanonischen Evidence-Report als JSON speichern")
    sub.add_parser("self-check",
                   help="Synthetic-Fixture-Selbstpruefung (SYNTHETIC_TEST_DATA)")
    args = parser.parse_args(argv)

    if args.command == "self-check":
        return _selbstpruefung()
    try:
        ergebnis = run_cycle(args.ledger)
    except (MasterDaemonKernError, OSError) as exc:
        print(json.dumps({"status": "REJECTED", "reason": str(exc)}, ensure_ascii=False),
              file=sys.stderr)
        return 2
    zyklus = ergebnis["zyklus"]
    if args.out:
        save_report(ergebnis["evidence_report"], args.out)
    print(json.dumps(zyklus, ensure_ascii=False, default=str))
    return 0 if zyklus["zyklus_status"] == "VERIFIZIERT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
