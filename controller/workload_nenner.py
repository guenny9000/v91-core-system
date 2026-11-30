#!/usr/bin/env python3
"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Workload-Nenner (Issue #419 letzter offener Design-Rest):
Normalisierung von Einsparwerten auf Produktion, Belegung oder
Service-Level (V91-RESOURCE-SAVINGS-VERIFICATION-PROTOCOL, Abschnitt 4).
Bisher war saved_per_sample nur pro Sample; diese Schicht macht den
Nenner explizit, messpflichtig und fail-closed.

Zustaende je Auswertung:
- NORMALIZED      : Wert und Nenner endlich, Nenner > 0, Fenster
                    vollstaendig ueberdeckt, Einheit erlaubt.
- NICHT_GEPRUEFT  : Nenner fehlt / 0 / nicht endlich, Einheit nicht
                    erlaubt, Fenster nicht ueberdeckt oder Zeitstempel
                    naiv. NIE ein 0-Ersatz, NIE Teilnormalisierung.

Ehrliche Grenzen:
- NENNER != MESSUNG: diese Schicht rechnet, sie misst nicht. Der
  Nennerwert muss vom Aufrufer aus einer echten Quelle kommen
  (ANNAHME != MESSUNG); CALIBRATED-Status des Quell-Sensors bleibt
  Sache von calibration_status.py.
- NORMALIZED != INDEPENDENTLY_VERIFIED (Protokoll Abschnitt 6).
- KEIN zweites Savings-Modul: die Einsparwerte selbst kommen aus
  impact.py / net_saving.py (REUSE, NO_DUPLICATE_SYSTEMS). Hier wird
  nur dividiert und geprueft, nie neu berechnet.
- Kein Daemon, keine Netzwerk-Calls, keine Zustandsaenderung.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from typing import Any, Dict

# Normalisierungs-Einheiten laut Protokoll Abschnitt 4
ALLOWED_UNITS = ("produktion", "belegung", "service_level")

NORMALIZED = "NORMALIZED"
NICHT_GEPRUEFT = "NICHT_GEPRUEFT"
REVIEW_STATUS = "WORKLOAD_REVIEW_ONLY"
FORMAT_VERSION = "v91.workload_nenner.v1"


class WorkloadNennerError(ValueError):
    """Eingabe kann nicht ehrlich ausgewertet werden (fail-closed)."""


def _finite_number(value: Any, label: str) -> float:
    """Endliche Zahl Pflicht; bool wird abgelehnt (bool ist int-Subklasse)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise WorkloadNennerError(f"{label} must be a plain finite number")
    number = float(value)
    if number != number or number in (float("inf"), float("-inf")):
        raise WorkloadNennerError(f"{label} must be finite")
    return number


def _parse_tz_timestamp(value: Any, field: str) -> datetime.datetime:
    """Zeitstempel Pflicht tz-bewusst; naive Werte werden verworfen (nie still UTC)."""
    if not isinstance(value, str) or not value.strip():
        raise WorkloadNennerError(f"{field} must be a non-empty ISO-8601 string")
    try:
        parsed = datetime.datetime.fromisoformat(value.strip())
    except ValueError as exc:
        raise WorkloadNennerError(f"{field} is not ISO-8601: {value}") from exc
    if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
        raise WorkloadNennerError(f"{field} must be timezone-aware; naive timestamps are rejected")
    return parsed


def pruefe_fenster(saving_start: Any, saving_end: Any,
                   workload_start: Any, workload_end: Any) -> None:
    """Fenster-Pflicht: der Workload-Zeitraum muss den Savings-Zeitraum VOLL
    ueberdecken; andernfalls wird NICHT normalisiert (fail-closed).
    Raises WorkloadNennerError bei jeder Luecke."""
    s0 = _parse_tz_timestamp(saving_start, "saving_start")
    s1 = _parse_tz_timestamp(saving_end, "saving_end")
    w0 = _parse_tz_timestamp(workload_start, "workload_start")
    w1 = _parse_tz_timestamp(workload_end, "workload_end")
    if s1 <= s0:
        raise WorkloadNennerError("saving_end must be after saving_start")
    if w1 <= w0:
        raise WorkloadNennerError("workload_end must be after workload_start")
    if w0 > s0 or w1 < s1:
        raise WorkloadNennerError(
            "workload window must fully cover the saving window; "
            "partial coverage is NOT normalized")


def normalize_saving(saving_value: Any, workload_value: Any, einheit: Any) -> Dict[str, Any]:
    """Ein Einsparwert -> normalisierter Wert (NENNER-Pflicht, fail-closed).

    Liefert NUR NORMALIZED mit echter Division oder NICHT_GEPRUEFT mit Grund.
    Es gibt KEINEN 0-Ersatz und KEINE Teilnormalisierung.
    """
    grund: str
    if not isinstance(einheit, str) or einheit.strip().lower() not in ALLOWED_UNITS:
        return {
            "status": NICHT_GEPRUEFT,
            "grund": "einheit_nicht_erlaubt",
            "erlaubt": list(ALLOWED_UNITS),
            "review_status": REVIEW_STATUS,
        }
    einheit = einheit.strip().lower()
    try:
        wert = _finite_number(saving_value, "saving_value")
        nenner = _finite_number(workload_value, "workload_value")
    except WorkloadNennerError as exc:
        return {
            "status": NICHT_GEPRUEFT,
            "grund": str(exc),
            "review_status": REVIEW_STATUS,
        }
    if nenner <= 0.0:
        return {
            "status": NICHT_GEPRUEFT,
            "grund": "workload_value muss > 0 sein (0/fehlender Nenner wird nie als 0 ausgegeben)",
            "review_status": REVIEW_STATUS,
        }
    return {
        "status": NORMALIZED,
        "saving_value": wert,
        "workload_value": nenner,
        "einheit": einheit,
        "normalized_value": wert / nenner,
        "review_status": REVIEW_STATUS,
        "format": FORMAT_VERSION,
    }


def evaluate(saving: Any, workload: Any) -> Dict[str, Any]:
    """Savings-Eintrag + Workload-Eintrag -> ehrlicher Auswertungs-Record.

    Beide Eintraege muessen Dicts sein; der Savings-Eintrag braucht
    saving_start/saving_end, der Workload-Eintrag workload_start/
    workload_end. Fenster-Luecken fuehren zu NICHT_GEPRUEFT.
    """
    if not isinstance(saving, dict) or not isinstance(workload, dict):
        raise WorkloadNennerError("saving and workload entries must be objects")
    base = {"status": NICHT_GEPRUEFT, "review_status": REVIEW_STATUS, "format": FORMAT_VERSION}
    try:
        pruefe_fenster(
            saving.get("saving_start"), saving.get("saving_end"),
            workload.get("workload_start"), workload.get("workload_end"))
    except WorkloadNennerError as exc:
        base["grund"] = str(exc)
        return base
    result = normalize_saving(saving.get("saving_value"), workload.get("workload_value"), workload.get("einheit"))
    if result["status"] == NICHT_GEPRUEFT:
        base["grund"] = result.get("grund", "unbekannt")
        if "erlaubt" in result:
            base["erlaubt"] = result["erlaubt"]
        return base
    return result


def _self_check() -> int:
    """Kurz-Selbstpruefung ohne Datenfiktion: nur echte Berechnungen."""
    ok = normalize_saving(10.0, 4.0, "produktion")
    bad = normalize_saving(10.0, 0.0, "produktion")
    checks = [
        ok["status"] == NORMALIZED and abs(ok["normalized_value"] - 2.5) < 1e-12,
        bad["status"] == NICHT_GEPRUEFT,
        normalize_saving(1.0, 1.0, "fremd_einheit")["status"] == NICHT_GEPRUEFT,
        normalize_saving(True, 1.0, "belegung")["status"] == NICHT_GEPRUEFT,
    ]
    payload = {"mechanism": "getestet", "reale_messreihe": NICHT_GEPRUEFT, "checks": checks}
    print(json.dumps(payload, ensure_ascii=True, sort_keys=True))
    return 0 if all(checks) else 1


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Workload-Nenner (fail-closed)")
    parser.add_argument("--self-check", action="store_true", help="Kurz-Selbstpruefung")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    parser.print_usage()
    return 2


if __name__ == "__main__":
    sys.exit(main())
