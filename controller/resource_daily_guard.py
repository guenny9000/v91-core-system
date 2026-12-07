#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

RESOURCE_DAILY Duplikat-Schutz (Betreiber-Regel 4 des Taeglich-Laufs,
29.11.2026): Vor jedem Ledger-Append wird das frisch abgerufene
Ergebnis mit dem LETZTEN Record derselben Metrik+Region im selben
Ledger verglichen. Bei UNVERAENDERTEM wert UND unveraendertem
quelle_ts wird KEIN neuer Record angelegt (KEIN Datenmuell, KEIN PR,
nur Kurzmeldung 'unveraendert').

Bisher war diese Regel nur Lauf-Doktrin (vom ausfuehrenden Agenten
per Hand befolgt), nirgends gepruefter Code. Dieser Baustein
verriegelt sie als deterministische, NUR LESENDEN Entscheidungsfunktion.

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/ledger.py bleibt ALLEINVERBINDLICH fuer Kette und Append;
  dieser Guard ruft NUR verify_chain (fail-closed) und liest die
  JSONL-Zeilen lesend. KEIN zweiter Ledger, KEINE zweite Hash-Logik,
  KEIN Schreiben.
- controller/measurement_ingest.py bleibt alleinverbindlich fuer die
  Messwert-Validierung; der Guard bewertet NICHT, er vergleicht nur
  wert/quellets-Identitaet.
- Die Adapter (energy_charts_adapter, who_gho_bridge) bleiben
  alleinverbindlich fuer Abruf und Record-Erzeugung; der Guard
  entscheidet NUR, OB ein fertiger Kandidat angehaengt wird.

Verbindliche Regeln:
- EXAKTER Vergleich: wert und quelle_ts muessen EXAKT identisch sein
  (KEINE Toleranz, KEINE Rundung, KEINE_STUMME_KORREKTUR).
- Nur (metrik, region)-Paare im SELBEN Ledger zaehlen als Vorrecord.
- SEQUENZ IN EINEM BATCH (Haertung 07.12.2026): Die Regel gilt VOR
  JEDEM Append, also auch zwischen den Kandidaten EINES Aufrufs. Ein
  mit ANHAENGEN entschiedener Kandidat wird intern zum prospektiven
  letzten Record seiner (metrik, region); ein spaeterer Kandidat
  desselben Batches mit EXAKT identischem wert UND quelle_ts wird
  UNVERAENDERT entschieden (vorher wurden beide angehaengt, das war
  eine gemessene In-Batch-Luecke). Die interne Mappe ist KEIN
  Schreiben; NUR_LESER bleibt unberuehrt.
- UNKNOWN-Records (status NICHT_GEPRUEFT, wert null) werden NIE als
  Duplikat unterdrueckt: jeder (fehlgeschlagene) ABRUF ist ein
  eigenes Ereignis und bleibt zu dokumentieren (Adapter-Vertrag:
  EIN ABRUF -> EIN Record). wert null + quelle_ts null sind kein
  Beweis fuer 'unveraendert' (UNKNOWN != PASS).
- Ein Kandidat mit status NICHT_GEPRUEFT wird daher IMMER als
  ANHAENGEN entschieden (auch mehrfach im selben Batch).
- Fail-closed: ist die Kette INVALID, wirft der Guard (KEIN
  Entscheid auf kaputtem Fundament, kein Stillschweigen).

Ehrliche Grenzen (bindend):
- NUR LESER: dieses Modul schreibt nie, sperrt nie, loescht nie
  (ISOLATE_NOT_DESTROY). Die Batch-Sequenzpflege geschieht NUR in der
  internen Vergleichsmappe des jeweiligen Aufrufs.
- Vergleicht NUR die letzten Records; aeltere Veraenderungen in der
  Mitte der Historie zaehlen nicht (die Kette bleibt Massstab).
- KEIN Daemon, kein Scheduler, kein Netz (SCRIPTED != RUNNING);
  der Betriebstab bleibt aussen (Betreiber-Lauf RESOURCE_DAILY).
- GUARD != MESSUNG: er verriegelt eine Lauf-Regel, er produziert
  KEINE eigenen Werte (ANBIETERWERT != EIGENE MESSUNG bleibt).

Exit-Codes (deterministisch):
- 0 OK (Entscheidung ausgegeben, auch UNVERAENDERT)
- 1 Nutzungs-/Eingabefehler (bad JSON, fehlende Felder)
- 3 Ledgerfehler (Kette INVALID, Datei unlesbar)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Optional

try:
    from controller import ledger
except ImportError:  # direkter Start aus controller/ (flat-Pfad)
    import ledger  # type: ignore

NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
AKTION_ANHAENGEN = "ANHAENGEN"
AKTION_UNVERAENDERT = "UNVERAENDERT"

HONESTY_LIMITS = (
    "NUR_LESER, EXAKTER_VERGLEICH (KEINE Toleranz), UNKNOWN != PASS, "
    "BATCH_SEQUENZ (Regel gilt vor JEDEM Append), KEIN Daemon, "
    "GUARD != MESSUNG, Kette bleibt Massstab (verify_chain fail-closed)"
)

# Pflichtfelder eines Kandidaten (Adapter-Vertrag energy_charts/who_gho).
PFLICHTFELDER = ("metrik", "region", "wert", "quelle_ts", "status")


def _normalisiere_wert(wert: Any) -> Any:
    """bool ist KEIN Zahlenwert (Exaktheit, kein Raten)."""
    if isinstance(wert, bool):
        return None
    return wert


def _kandidat_pruefen(kandidat: Any) -> dict[str, Any]:
    """Fail-closed Kandidatenpruefung: fehlende Felder -> ValueError."""
    if not isinstance(kandidat, dict):
        raise ValueError("kandidat muss ein JSON-Objekt sein")
    for feld in PFLICHTFELDER:
        if feld not in kandidat:
            raise ValueError("kandidat fehlt Pflichtfeld: %s" % feld)
    if not isinstance(kandidat["metrik"], str) or not kandidat["metrik"]:
        raise ValueError("metrik muss nichtleerer String sein")
    if not isinstance(kandidat["region"], str) or not kandidat["region"]:
        raise ValueError("region muss nichtleerer String sein")
    return kandidat


def letzter_record_je_metrik(ledger_path: str) -> dict[tuple[str, str], dict[str, Any]]:
    """Letzten Payload je (metrik, region) NUR LESEND ermitteln.

    Fail-closed: verify_chain zuerst; INVALID -> Exception, keine
    Entscheidung auf kaputtem Fundament.
    """
    report = ledger.verify_chain(ledger_path)
    if not report["chain_valid"]:
        raise ValueError("ledger integrity violation: %s" % report["errors"][:3])
    letzte: dict[tuple[str, str], dict[str, Any]] = {}
    if not os.path.exists(ledger_path):
        return letzte
    with open(ledger_path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            rec = json.loads(line)
            payload = rec.get("payload", {})
            metrik = payload.get("metrik")
            region = payload.get("region")
            if isinstance(metrik, str) and isinstance(region, str):
                letzte[(metrik, region)] = payload
    return letzte


def ist_duplikat(letzter: Optional[dict[str, Any]], kandidat: dict[str, Any]) -> bool:
    """Betreiber-Regel 4 als Code: wert UND quelle_ts EXAKT identisch.

    UNKNOWN-Records zaehlen NIE als Duplikat (wert null ist kein Beweis,
    UNKNOWN != PASS). Fehlt der Vorrecord, ist der Kandidat immer neu.
    """
    kandidat = _kandidat_pruefen(kandidat)
    if kandidat.get("status") == NICHT_GEPRUEFT:
        return False
    if not isinstance(letzter, dict):
        return False
    if letzter.get("status") == NICHT_GEPRUEFT:
        return False
    return (_normalisiere_wert(letzter.get("wert")) ==
            _normalisiere_wert(kandidat.get("wert"))
            and letzter.get("quelle_ts") == kandidat.get("quelle_ts"))


def entscheide(ledger_path: str, kandidaten: list) -> list[dict[str, Any]]:
    """Je Kandidat: ANHAENGEN oder UNVERAENDERT (KEIN Schreiben).

    SEQUENZ IN EINEM BATCH (Haertung 07.12.2026): Betreiber-Regel 4
    gilt VOR JEDEM Append. Ein mit ANHAENGEN entschiedener Kandidat
    wird daher intern zum prospektiven letzten Record seiner
    (metrik, region), damit ein spaeterer, EXAKT identischer Kandidat
    im SELBEN Batch UNVERAENDERT wird (vorher: beide ANHAENGEN =
    gemessene In-Batch-Luecke). Die Pflege betrifft NUR die interne
    Vergleichsmappe dieses Aufrufs; die Ledger-Datei wird nicht
    beruehrt (NUR_LESER bleibt verriegelt).
    """
    if not isinstance(kandidaten, list):
        raise ValueError("kandidaten muss eine JSON-Liste sein")
    letzte = letzter_record_je_metrik(ledger_path)
    entscheidungen = []
    for roh in kandidaten:
        kandidat = _kandidat_pruefen(roh)
        schluessel = (kandidat["metrik"], kandidat["region"])
        vorrecord = letzte.get(schluessel)
        duplikat = ist_duplikat(vorrecord, kandidat)
        if not duplikat:
            letzte[schluessel] = kandidat
        entscheidungen.append({
            "metrik": kandidat["metrik"],
            "region": kandidat["region"],
            "aktion": AKTION_UNVERAENDERT if duplikat else AKTION_ANHAENGEN,
            "grund": ("wert und quelle_ts unveraendert gegenueber letztem "
                      "Record (Betreiber-Regel 4, kein neuer Record)")
                     if duplikat else
                     ("neuer wert oder neuer quelle_ts bzw. kein Vorrecord "
                      "bzw. UNKNOWN-Ereignis (jeder Abruf bleibt dokumentiert)"),
            "honesty_limits": HONESTY_LIMITS,
        })
    return entscheidungen


def self_check() -> dict[str, Any]:
    """Mechanismus-Pruefung OHNE Ledger und OHNE Netz."""
    return {
        "schema": "v91.resource_daily_guard.selfcheck.v1",
        "aktionen": sorted([AKTION_ANHAENGEN, AKTION_UNVERAENDERT]),
        "regel": ("wert UND quelle_ts exakt identisch -> UNVERAENDERT, "
                  "je Append auch innerhalb eines Batches"),
        "unknown_wird_duplikat": False,
        "in_batch_sequenz": True,
        "schreibt": False,
        "betrieb": NICHT_GEPRUEFT,
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="resource_daily_guard",
        description=("Duplikat-Schutz RESOURCE_DAILY: ANHAENGEN/UNVERAENDERT "
                      "je Kandidat gegen den letzten Ledger-Record (KEIN "
                      "Daemon, NUR LESER)"),
    )
    parser.add_argument("--self-check", action="store_true",
                        help="Mechanismus pruefen, kein Ledger, kein Netz")
    parser.add_argument("--ledger", default=None,
                        help="Pfad zur HashChainLedger-JSONL (nur mit --check)")
    parser.add_argument("--check", default=None, metavar="JSON",
                        help=("Kandidaten als JSON-Liste von Record-Payloads "
                              "(metrik, region, wert, quelle_ts, status)"))
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(self_check(), sort_keys=True))
        return 0
    if args.check is None:
        print("keine Aktion (--self-check oder --check JSON --ledger PFAD)",
              file=sys.stderr)
        return 1
    if not args.ledger:
        print("--ledger Pfad fehlt (fail-closed)", file=sys.stderr)
        return 1
    try:
        kandidaten = json.loads(args.check)
        entscheidungen = entscheide(args.ledger, kandidaten)
    except ValueError as exc:
        print("Eingabefehler: %s" % exc, file=sys.stderr)
        return 1
    except Exception as exc:
        print("Betriebsfehler: %s" % exc, file=sys.stderr)
        return 3
    print(json.dumps(entscheidungen, sort_keys=True, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
