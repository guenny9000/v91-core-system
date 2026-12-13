"""V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Kalibrierungs-Bruecke (Issue #419-Rest):
Verbindet measurement_ingest (calibration_ref-Praesenz pro Messung)
mit calibration_status (Sensor-Register) zu EINEM pruefbaren Verdict
pro Messung. Die Bruecke annotiert nur; sie aendert niemals den
Ingest-Status und sie ist kein zweites Register (NO_DUPLICATE_SYSTEMS:
REUSE von evaluate_sensor und validate_measurement).

Verdicts:
- KALIBRIERT      : Sensor-Eintrag CALIBRATED zum Pruefzeitpunkt UND
                    calibration_ref der Messung stimmt mit der
                    Evidenz-Referenz des Eintrags ueberein (String-
                    vergleich, strukturell; KEIN Wahrheitsbeweis).
- REF_MISMATCH    : Eintrag CALIBRATED, aber calibration_ref passt
                    nicht zur Evidenz-Referenz des Eintrags.
- NICHT_KALIBRIERT: Eintrag vorhanden, aber EXPIRED oder
                    REVIEW_REQUIRED zum Pruefzeitpunkt.
- UNKNOWN         : kein Registereintrag fuer den Sensor ODER kein
                    calibration_ref an der Messung (MISSING_REFERENCE).

Ehrliche Grenzen:
- KALIBRIERT != ACCURATE: struktureller Abgleich, keine Messgenauigkeit.
- BRIDGE != KALIBRIERUNG: der physische Abgleich gegen Referenzgeraete
  bleibt Betreiber-Arbeit vor Ort (REGISTRY != KALIBRIERUNG).
- ANNOTATION != DEGRADIERUNG: ein VALIDMessung bleibt VALID; das
  Kalibrierungs-Verdict ist ein zusaetzliches Feld, die Quarantine-
  Entscheidung bleibt bei der Pipeline.
- Kein Daemon, keine Netzwerk-Calls, keine Sensoraenderung.
  SCRIPTED != RUNNING.
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys
from typing import Any, Dict, List, Mapping, Optional

# Skript-Modus: controller/-Ordner aus sys.path nehmen, damit das
# Namespace-Paket 'controller' nicht von controller.py schattiert wird
# (#460-Schatten, Reparatur nach workload_norm.py-Muster), dann ROOT.
_HERE = pathlib.Path(__file__).resolve().parent
_ROOT = str(_HERE.parent)
if sys.path and pathlib.Path(sys.path[0]).resolve() == _HERE:
    sys.path.pop(0)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from controller.calibration_status import (  # noqa: E402
    CALIBRATED,
    EXPIRED,
    REVIEW_REQUIRED,
    UNKNOWN,
    CalibrationStatusError,
    evaluate_sensor,
)
from controller.measurement_ingest import (  # noqa: E402
    RawMeasurement,
    ValidationResult,
    validate_measurement,
)

KALIBRIERT = "KALIBRIERT"
REF_MISMATCH = "REF_MISMATCH"
NICHT_KALIBRIERT = "NICHT_KALIBRIERT"
REVIEW_STATUS = "CALIBRATION_REVIEW_ONLY"

_HONEST_LIMITS = [
    "KALIBRIERT != ACCURATE: structural match only, not measurement accuracy",
    "BRIDGE != KALIBRIERUNG: physical comparison against reference devices remains operator work",
    "ANNOTATION != DEGRADATION: a VALID measurement stays VALID; quarantine decisions stay with the pipeline",
]


def _parse_now(now: Any) -> datetime.datetime:
    if isinstance(now, str):
        try:
            parsed = datetime.datetime.fromisoformat(now.strip())
        except ValueError as exc:
            raise CalibrationStatusError(f"now is not ISO-8601: {now}") from exc
    elif isinstance(now, datetime.datetime):
        parsed = now
    else:
        raise CalibrationStatusError("now must be a tz-aware datetime or ISO-8601 string")
    if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
        raise CalibrationStatusError("now must be timezone-aware; naive timestamps are rejected")
    return parsed


def _evidence_value(evidence: Any) -> Optional[str]:
    """Evidenz-Referenz auf ihren vergleichbaren String-Wert reduzieren."""
    if isinstance(evidence, str):
        return evidence.strip()
    if isinstance(evidence, dict) and isinstance(evidence.get("value"), str):
        return evidence["value"].strip()
    return None


def _find_entry(sensor_id: str, entries: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(entries, list):
        raise CalibrationStatusError("entries must be a list")
    match: Optional[Dict[str, Any]] = None
    for entry in entries:
        if isinstance(entry, dict) and entry.get("sensor_id") == sensor_id:
            if match is not None:
                raise CalibrationStatusError(f"duplicate sensor_id: {sensor_id}")
            match = entry
    return match


def bewerte_kalibrierung(
    sensor_id: Any,
    calibration_ref: Any,
    entries: Any,
    now: Any,
) -> Dict[str, Any]:
    """EIN pruefbares Kalibrierungs-Verdict fuer eine Messung (fail-closed)."""
    if not isinstance(sensor_id, str) or not sensor_id.strip():
        raise CalibrationStatusError("sensor_id needs a non-empty name")
    sensor_id = sensor_id.strip()
    now_dt = _parse_now(now)
    entry = _find_entry(sensor_id, entries)

    result: Dict[str, Any] = {
        "sensor_id": sensor_id,
        "review_status": REVIEW_STATUS,
        "honest_limits": list(_HONEST_LIMITS),
    }
    if calibration_ref is None or (isinstance(calibration_ref, str) and not calibration_ref.strip()):
        result.update({"verdict": UNKNOWN, "reason": "MISSING_REFERENCE"})
        return result
    if not isinstance(calibration_ref, str):
        raise CalibrationStatusError("calibration_ref must be a string when provided")
    ref = calibration_ref.strip()

    if entry is None:
        result.update({"verdict": UNKNOWN, "reason": "KEIN_REGISTEREINTRAG"})
        return result

    state = evaluate_sensor(entry, now_dt)["state"]
    if state != CALIBRATED:
        result.update({"verdict": NICHT_KALIBRIERT, "reason": f"SENSOR_STATE_{state}"})
        return result

    evidence_value = _evidence_value(entry.get("evidence"))
    if evidence_value is not None and evidence_value == ref:
        result.update({"verdict": KALIBRIERT, "reason": "REF_MATCHES_CALIBRATED_ENTRY"})
    else:
        result.update({"verdict": REF_MISMATCH, "reason": "CALIBRATED_ENTRY_REFS_DIFFERENT"})
    return result


def ergaenze_validation(
    measurement: RawMeasurement,
    specs: Mapping[str, Any],
    entries: Any,
    now: Any,
) -> ValidationResult:
    """validate_measurement ausfuehren UND Kalibrierungs-Verdict annotieren.

    Die Bruecke aendert nie den Ingest-Status; sie setzt zusaetzlich
    das Feld 'kalibrierungs_verdict' auf dem ValidationResult.
    """
    result = validate_measurement(measurement, specs)
    verdict = bewerte_kalibrierung(
        result.original.sensor_id,
        result.original.calibration_ref,
        entries,
        now,
    )
    result.kalibrierungs_verdict = verdict["verdict"]  # type: ignore[attr-defined]
    result.kalibrierungs_reason = verdict["reason"]  # type: ignore[attr-defined]
    return result


def _self_check() -> int:
    fixture_entries = [
        {
            "sensor_id": "power_meter_1",
            "evidence": "ledger::cal-001",
            "calibrated_at": "2026-12-01T10:00:00+00:00",
        }
    ]
    verdict = bewerte_kalibrierung(
        "power_meter_1", "ledger::cal-001", fixture_entries, "2026-12-13T18:00:00+00:00"
    )
    ok = verdict["verdict"] == KALIBRIERT
    print(json.dumps({"self_check": "PASS" if ok else "FAIL", "verdict": verdict}, ensure_ascii=True))
    return 0 if ok else 1


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fail-closed calibration bridge: measurement calibration_ref vs sensor registry"
    )
    parser.add_argument("--self-check", action="store_true", help="synthetic fixture, no real data")
    parser.add_argument("input", nargs="?", help="JSON file {'sensor_id','calibration_ref','entries','now'} or '-' for stdin")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    if not args.input:
        parser.error("input required unless --self-check")
    try:
        raw = sys.stdin.read() if args.input == "-" else open(args.input, "r", encoding="utf-8").read()
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise CalibrationStatusError("input must be a JSON object")
        verdict = bewerte_kalibrierung(
            data.get("sensor_id"), data.get("calibration_ref"), data.get("entries", []), data.get("now")
        )
    except (CalibrationStatusError, ValueError, TypeError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(verdict, ensure_ascii=True, indent=2))
    return 0 if verdict["verdict"] == KALIBRIERT else 1


if __name__ == "__main__":
    raise SystemExit(main())
