#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------

Energy-Charts-Ledger-Export: deterministische, nur-lesende Bruecke vom
echten RESOURCE_DAILY-Ledger (HashChainLedger-JSONL, geschrieben von
controller/energy_charts_adapter.py) in das Zeilen-Format von
controller/impact.py, damit die Kette

  echter Abruf (Adapter) -> Ledger (HashChainLedger)
      -> Export (dieses Modul) -> v91_cli.py impact (CSV)

durchgaengig und deterministisch auf ECHTEN Daten laeuft. KEIN Netz,
KEIN Daemon, KEIN Schreiben ins Ledger (nur Lesen plus eine CSV-Datei,
die der Aufrufer als Ausgabepfad uebergibt).

REUSE-Abgrenzung (NO_DUPLICATE_SYSTEMS):
- controller/ledger.py bleibt ALLEINVERBINDLICH fuer die Ketten-
  Verifikation (verify_chain) und das Schreiben (HashChainLedger).
  Dieses Modul prueft die Kette nicht selbst nach und schreibt nie
  in das Ledger.
- controller/energy_charts_adapter.py bleibt ALLEINVERBINDLICH fuer
  den echten Abruf (poll_once) und das Anhaengen der Records.
- controller/impact.py bleibt ALLEINVERBINDLICH fuer Validitaet
  (VALID / NOT_SIGNIFICANT / DQI / Signifikanz). Der Export bewertet
  nichts und erfindet keine Werte; erordnet nur bestehende,
  als VALID gesicherte Anbieterwerte in das erwartete Format.

Ehrliche Grenzen (hier und im NACHWEIS ausgewiesen):
- ANBIETERWERT != EIGENE MESSUNG: Quelle bleibt energy-charts
  (Datenbasis ENTSO-E Transparency, Lizenz CC BY 4.0 Fraunhofer ISE).
- KEINE_IMPUTATION: Records mit status != "VALID" werden gezaehlt und
  ausgewiesen (ausschluss_nach_status), nie still korrigiert oder
  ergaenzt. Kein 0-Ersatz fuer fehlende Werte.
- UNKNOWN != PASS: Eine unbekannte Metrik oder 0 nutzbare Records
  ergeben status NICHT_GEPRUEFT, keinen Fehler und keine Erfindung.
- Wenige Records sind ein ECHTES Ergebnis: Der Impact-Lauf braucht
  Baseline- UND After-Fenster je min_samples; mit wenigen Tages-
  Records ist UNZUREICHEND die richtige Antwort des Impact-Kerns.
- SCRIPTED != INSTALLED: Dieses Modul ist reiner Determinismus ohne
  Installation; ein taeglicher Lauf bleibt Betreiber-Inbetriebnahme.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from datetime import datetime
from typing import Any

if __package__ in (None, ""):  # Skript-Modus wie energy_charts_adapter.py
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ledger  # noqa: E402
    import impact  # noqa: E402
else:  # Paket-Modus
    from . import ledger  # type: ignore[no-redef]
    from . import impact  # type: ignore[no-redef]

SCHEMA = "v91.energy_ledger_export.v1"
QUELLE_TS_FELD = "quelle_ts"
WERT_FELD = "wert"
STATUS_FELD = "status"
METRIK_FELD = "metrik"
DEFAULT_SOURCE_TYPE = "calculated"  # ANBIETERWERT != EIGENE MESSUNG
CSV_HEADER = ["timestamp", "value", "source_type"]
HONESTY_LIMITS = (
    "CLAIM != EVIDENCE, ANBIETERWERT != EIGENE MESSUNG, "
    "KEINE_IMPUTATION, KEINE_STUMME_KORREKTUR, UNKNOWN != PASS, "
    "EXPORT != VALIDITAET (Validitaet entscheidet impact.py), "
    "Lizenz CC BY 4.0 Fraunhofer ISE / energy-charts, "
    "Datenbasis ENTSO-E Transparency (Namensnennung Betriebspflicht)"
)


def _fail(nachricht: str) -> None:
    raise ValueError(nachricht)


def _tz_aware_iso(wert: Any, seq: int) -> datetime:
    if not isinstance(wert, str) or not wert.strip():
        _fail(f"seq {seq}: {QUELLE_TS_FELD} fehlt oder ist leer (fail-closed)")
    try:
        zeitstempel = datetime.fromisoformat(wert.replace("Z", "+00:00"))
    except ValueError as exc:
        _fail(f"seq {seq}: {QUELLE_TS_FELD} ist kein ISO-Zeitstempel (fail-closed): {exc}")
    if zeitstempel.tzinfo is None or zeitstempel.utcoffset() is None:
        # Naive Zeitstempel sind mehrdeutig; Ablehnung ist die einzige
        # fail-closed Wahl (nie UTC raten, nie imputieren).
        _fail(f"seq {seq}: {QUELLE_TS_FELD} ist nicht zeitzonen-bewusst (fail-closed)")
    return zeitstempel


def _endlicher_wert(record: dict[str, Any], seq: int) -> float:
    if WERT_FELD not in record:
        _fail(f"seq {seq}: Feld {WERT_FELD} fehlt (fail-closed)")
    roh = record[WERT_FELD]
    if isinstance(roh, bool) or not isinstance(roh, (int, float)):
        _fail(f"seq {seq}: {WERT_FELD} ist nicht numerisch (fail-closed)")
    wert = float(roh)
    if not math.isfinite(wert):
        _fail(f"seq {seq}: {WERT_FELD} ist nicht endlich (fail-closed)")
    grenzen = record.get("validierungs_grenzen")
    if isinstance(grenzen, dict):
        minimum = grenzen.get("min")
        maximum = grenzen.get("max")
        if isinstance(minimum, (int, float)) and not isinstance(minimum, bool) and wert < float(minimum):
            _fail(f"seq {seq}: {WERT_FELD} {wert} unterhalb eigener validierungs_grenzen.min (fail-closed)")
        if isinstance(maximum, (int, float)) and not isinstance(maximum, bool) and wert > float(maximum):
            _fail(f"seq {seq}: {WERT_FELD} {wert} oberhalb eigener validierungs_grenzen.max (fail-closed)")
    return wert


def lade_records(ledger_pfad: str) -> list[tuple[int, dict[str, Any]]]:
    """Kette verifizieren (REUSE ledger.verify_chain) und Payloads lesen.

    Fail-closed: fehlende Datei oder verletzte Kette => ValueError.
    """
    if not isinstance(ledger_pfad, str) or not ledger_pfad.strip():
        _fail("ledger_pfad fehlt (fail-closed)")
    if not os.path.exists(ledger_pfad):
        _fail(f"Ledger-Datei existiert nicht (fail-closed): {ledger_pfad}")
    bericht = ledger.verify_chain(ledger_pfad)
    if not isinstance(bericht, dict) or not bericht.get("chain_valid", False):
        fehler = bericht.get("errors", [])[:3] if isinstance(bericht, dict) else []
        _fail(f"Ledger-Integritaet verletzt (fail-closed): {fehler}")
    ergebnis: list[tuple[int, dict[str, Any]]] = []
    with open(ledger_pfad, encoding="utf-8") as datei:
        for zeile in datei:
            if not zeile.strip():
                continue
            try:
                satz = json.loads(zeile)
                payload = satz["payload"]
            except (ValueError, KeyError, TypeError) as exc:
                _fail(f"Ledger-Zeile nicht lesbar (fail-closed): {exc}")
            if not isinstance(payload, dict):
                _fail("Ledger-Payload ist kein Objekt (fail-closed)")
            seq = satz.get("seq")
            if not isinstance(seq, int):
                _fail("Ledger-seq fehlt oder ist nicht ganzzahlig (fail-closed)")
            ergebnis.append((seq, payload))
    if len(ergebnis) != bericht.get("records_checked", -1):
        _fail("Gelesene Records != verifizierte Records (fail-closed)")
    return ergebnis


def export_messreihe(
    ledger_pfad: str,
    metrik: str,
    source_type: str = DEFAULT_SOURCE_TYPE,
) -> dict[str, Any]:
    """ECHTE Ledger-Records einer Metrik in impact-Zeilen ueberfuehren.

    Nur-lesend, deterministisch (Zeilen nach quelle_ts sortiert),
    ohne Imputation und ohne Bewertung. Validitaet entscheidet
    ausdruecklich impact.py, nicht dieser Export.
    """
    if not isinstance(metrik, str) or not metrik.strip():
        _fail("metrik fehlt oder ist leer (fail-closed)")
    if source_type not in impact.SOURCE_CONFIDENCE:
        _fail(
            "source_type unzulaessig (fail-closed): "
            f"{sorted(impact.SOURCE_CONFIDENCE)}"
        )
    records = lade_records(ledger_pfad)
    zeilen: list[tuple[datetime, dict[str, str]]] = []
    ausschluss: dict[str, int] = {}
    andere_metriken: dict[str, int] = {}
    erster: dict[str, Any] | None = None
    for seq, payload in records:
        payload_metrik = payload.get(METRIK_FELD)
        if not isinstance(payload_metrik, str) or payload_metrik != metrik:
            schluessel = payload_metrik if isinstance(payload_metrik, str) else "UNBEKANNT"
            andere_metriken[schluessel] = andere_metriken.get(schluessel, 0) + 1
            continue
        status = payload.get(STATUS_FELD)
        if not isinstance(status, str) or not status:
            _fail(f"seq {seq}: status fehlt (fail-closed)")
        if status != "VALID":
            # KEINE_STUMME_KORREKTUR: zaehlen und ausweisen, nicht reparieren.
            ausschluss[status] = ausschluss.get(status, 0) + 1
            continue
        zeitstempel = _tz_aware_iso(payload.get(QUELLE_TS_FELD), seq)
        wert = _endlicher_wert(payload, seq)
        for pflicht in ("quelle", "sensor_id"):
            if not isinstance(payload.get(pflicht), str) or not str(payload[pflicht]).strip():
                _fail(f"seq {seq}: {pflicht} fehlt oder ist leer (fail-closed)")
        if erster is None:
            erster = payload
        zeilen.append(
            (
                zeitstempel,
                {
                    "timestamp": payload[QUELLE_TS_FELD],
                    "value": str(float(wert)),
                    "source_type": source_type,
                },
            )
        )
    zeilen.sort(key=lambda eintrag: eintrag[0])
    return {
        "schema": SCHEMA,
        "metrik": metrik,
        "ledger_pfad": os.path.abspath(ledger_pfad),
        "kette_geprueft_records": len(records),
        "rows": [zeile for _, zeile in zeilen],
        "anzahl_rows": len(zeilen),
        "ausgeschlossen_nach_status": ausschluss,
        "andere_metriken": andere_metriken,
        "quelle": (erster or {}).get("quelle"),
        "sensor_id": (erster or {}).get("sensor_id"),
        "einheit": (erster or {}).get("einheit"),
        "region": (erster or {}).get("region"),
        "source_type": source_type,
        "status": "EXPORTIERT" if zeilen else "NICHT_GEPRUEFT",
        "honesty_limits": HONESTY_LIMITS,
    }


def schreibe_csv(report: dict[str, Any], ausgabepfad: str) -> dict[str, Any]:
    """Report-Zeilen als impact-CSV schreiben (timestamp,value,source_type)."""
    if not isinstance(report, dict) or report.get("schema") != SCHEMA:
        _fail("report hat falsches Schema (fail-closed)")
    if not isinstance(ausgabepfad, str) or not ausgabepfad.strip():
        _fail("ausgabepfad fehlt (fail-closed)")
    rows = report.get("rows")
    if not isinstance(rows, list):
        _fail("report.rows fehlt (fail-closed)")
    for zeile in rows:
        if not isinstance(zeile, dict) or sorted(zeile.keys()) != sorted(CSV_HEADER):
            _fail("CSV-Zeile entspricht nicht dem impact-Format (fail-closed)")
    with open(ausgabepfad, "w", newline="", encoding="utf-8") as datei:
        schreiber = csv.DictWriter(datei, fieldnames=CSV_HEADER)
        schreiber.writeheader()
        schreiber.writerows(rows)
    return {
        "ausgabepfad": os.path.abspath(ausgabepfad),
        "geschriebene_zeilen": len(rows),
        "csv_header": ",".join(CSV_HEADER),
    }


def self_check() -> dict[str, Any]:
    """Mechanismus-Pruefung OHNE Netz, OHNE Ledger, OHNE Dateizugriff."""
    return {
        "schema": SCHEMA,
        "feld_abbildung": {
            "timestamp": QUELLE_TS_FELD,
            "value": WERT_FELD,
            "source_type": "Parameter (Default calculated, ANBIETERWERT != EIGENE MESSUNG)",
        },
        "csv_header": ",".join(CSV_HEADER),
        "zulaessige_source_type": sorted(impact.SOURCE_CONFIDENCE),
        "reuse": ["ledger.verify_chain", "impact.SOURCE_CONFIDENCE"],
        "netz_im_selbstcheck": False,
        "ledger_schreibzugriff": False,
        "betrieb": "NICHT_GEPRUEFT",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="energy_ledger_export",
        description=(
            "Echtes Energy-Charts-Ledger deterministisch in impact-CSV "
            "exportieren (nur lesend, kein Netz, kein Daemon)"
        ),
    )
    parser.add_argument("--self-check", action="store_true",
                        help="Mechanismus pruefen, kein Netz, kein Ledger")
    parser.add_argument("--export", default=None, metavar="METRIK",
                        help="Metrik aus dem Ledger exportieren")
    parser.add_argument("--ledger", default=None,
                        help="Pfad zur HashChainLedger-JSONL (nur mit --export)")
    parser.add_argument("--out", default=None,
                        help="CSV-Ausgabepfad (nur mit --export)")
    parser.add_argument("--source-type", default=DEFAULT_SOURCE_TYPE,
                        help=f"source_type fuer impact (eine aus {sorted(impact.SOURCE_CONFIDENCE)})")
    args = parser.parse_args(argv)

    if args.self_check:
        print(json.dumps(self_check(), sort_keys=True))
        return 0
    if args.export is None:
        print("keine Aktion (--self-check oder --export METRIK)", file=sys.stderr)
        return 1
    if not args.ledger or not args.out:
        print("--ledger und --out sind mit --export Pflicht (fail-closed)", file=sys.stderr)
        return 1
    try:
        report = export_messreihe(args.ledger, args.export, args.source_type)
        csv_nachweis = schreibe_csv(report, args.out)
    except ValueError as exc:
        print(f"Eingabe-/Integritaetsfehler: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:  # pragma: no cover
        print(f"Betriebsfehler: {exc}", file=sys.stderr)
        return 3
    print(json.dumps({**report, "rows": report["anzahl_rows"], "csv": csv_nachweis}, sort_keys=True))
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())