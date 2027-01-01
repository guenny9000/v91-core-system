#!/usr/bin/env python3
"""V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Kalibrierungs-Gate am Ingest-Pfad (Issue #419-Rest, REUSE statt Neubau).

Zweck: Die Kalibrierungs-Registry (controller/calibration_status.py) und
die Ingest-Validierung (controller/measurement_ingest.py, Felder
calibration_ref / calibration_status) existieren bisher getrennt. Dieses
Modul verbindet beide NUR-LESEND zu einem Gate je Messung: Registry-Zustand
je Sensor plus Messvalidierung ergeben einen Kalibrierungs-Gate-Status.
Kein zweites Register, keine zweite Validierungslogik (NO_DUPLICATE_SYSTEMS,
REUSE_BEFORE_BUILD).

Gate-Zustaende:
- CALIBRATION_OK        : Registry CALIBRATED UND Messung VALID UND die
                          Ingest-Validierung hat die Referenz als vorhanden
                          und strukturell gueltig erkannt.
- CALIBRATION_UNKNOWN   : Sensor ist nicht in der Registry (UNKNOWN != PASS).
- CALIBRATION_STALE     : Kalibrierungsfenster abgelaufen (EXPIRED).
- CALIBRATION_UNPROVEN  : Registry REVIEW_REQUIRED oder die Ingest-Referenz
                          fehlt bzw. ist ungueltig.
- MEASUREMENT_NOT_VALID : Messung QUARANTINE/REJECTED; das Messgate dominiert.

Ehrliche Grenzen:
- GATE != AUTORISIERUNG: das Gate entscheidet nichts, schaltet nichts,
  schreibt kein Ledger und aendert keine Sensoren; DETECTION !=
  AUTHORIZATION bleibt uneingeschraenkt.
- CALIBRATED != ACCURATE: die Registry prueft Struktur, keine Messgenauigkeit.
- SCRIPTED != RUNNING: kein Daemon, keine Netzwerk-Calls, kein Zustand.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any, List, Optional

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from calibration_status import (  # noqa: E402
    CALIBRATED,
    EXPIRED,
    REVIEW_REQUIRED,
    UNKNOWN,
    evaluate_calibration_registry,
)
from measurement_ingest import (  # noqa: E402
    MeasurementStatus,
    RawMeasurement,
    ValidationResult,
)

GATE_CALIBRATION_OK = "CALIBRATION_OK"
GATE_CALIBRATION_UNKNOWN = "CALIBRATION_UNKNOWN"
GATE_CALIBRATION_STALE = "CALIBRATION_STALE"
GATE_CALIBRATION_UNPROVEN = "CALIBRATION_UNPROVEN"
GATE_MEASUREMENT_NOT_VALID = "MEASUREMENT_NOT_VALID"

INGEST_REFERENCE_PRESENT = "REFERENCE_PRESENT_NOT_VERIFIED"

REVIEW_STATUS = "CALIBRATION_GATE_REVIEW_ONLY"

HONEST_LIMITS = [
    "GATE != AUTHORIZATION: read-only assessment, no ledger writes, no sensor changes",
    "CALIBRATED != ACCURATE: registry proves structure, not measurement accuracy",
    "UNKNOWN != PASS: an unregistered sensor never yields CALIBRATION_OK",
]


class CalibrationGateError(ValueError):
    """Eingabe kann nicht ehrlich bewertet werden (fail-closed)."""


def _registry_state_for_sensor(entries: Any, now: Any, sensor_id: str) -> str:
    """Registry-Zustaende via Bestandsmodul auswerten (REUSE, fail-closed)."""
    report = evaluate_calibration_registry(entries, now, [sensor_id])
    for sensor in report["sensors"]:
        if sensor["sensor_id"] == sensor_id:
            return sensor["state"]
    raise CalibrationGateError(
        "registry evaluation returned no state for the requested sensor"
    )


def assess_calibration_gate(
    measurement: RawMeasurement,
    validation_result: ValidationResult,
    registry_entries: Any,
    now: Any,
) -> dict:
    """NUR-LESENDEN Gate-Status je Messung ableiten (kein Ledger, kein Schreiben).

    Die Registry-Eingabe wird unverändert an das Bestandsmodul
    weitergegeben; ungueltige Registry-Eingaben raise fail-closed
    (durchgereicht, nicht abgefangen oder repariert).
    """
    if not isinstance(measurement, RawMeasurement):
        raise TypeError("measurement must be a RawMeasurement")
    if not isinstance(validation_result, ValidationResult):
        raise TypeError("validation_result must be a ValidationResult")
    if not isinstance(measurement.sensor_id, str) or not measurement.sensor_id.strip():
        raise CalibrationGateError("sensor_id must be a non-empty string")
    if validation_result.original is not measurement:
        # Das Ergebnis muss zu genau dieser Messung gehoeren; ein Mix
        # waere eine unbelegte Zuschreibung (CLAIM != EVIDENCE).
        raise CalibrationGateError(
            "validation_result does not belong to the given measurement"
        )

    sensor_id = measurement.sensor_id.strip()
    registry_state = _registry_state_for_sensor(registry_entries, now, sensor_id)
    measurement_status = validation_result.status
    ingest_calibration = validation_result.calibration_status

    if measurement_status == MeasurementStatus.VALID:
        if (
            registry_state == CALIBRATED
            and ingest_calibration == INGEST_REFERENCE_PRESENT
        ):
            gate = GATE_CALIBRATION_OK
        elif registry_state == UNKNOWN:
            gate = GATE_CALIBRATION_UNKNOWN
        elif registry_state == EXPIRED:
            gate = GATE_CALIBRATION_STALE
        else:
            # REVIEW_REQUIRED oder Ingest-Referenz fehlt bzw. ist ungueltig.
            gate = GATE_CALIBRATION_UNPROVEN
    else:
        gate = GATE_MEASUREMENT_NOT_VALID

    return {
        "sensor_id": sensor_id,
        "metric": measurement.metric,
        "measurement_status": measurement_status.value,
        "ingest_calibration_status": ingest_calibration,
        "registry_state": registry_state,
        "gate": gate,
        "gate_admissible_as_calibrated": gate == GATE_CALIBRATION_OK,
        "honest_limits": list(HONEST_LIMITS),
        "review_status": REVIEW_STATUS,
    }


def _self_check_demo() -> dict:
    """Eingebaute Demo mit SYNTHETIC_TEST_DATA (keine reale Messung)."""
    demo_measurement = RawMeasurement(
        sensor_id="demo-sensor",
        metric="load",
        value=1.5,
        unit="kW",
        timestamp="2026-12-01T00:00:00+00:00",
        source="direct_sensor",
        calibration_ref="ledger::demo-calibration",
    )
    demo_result = ValidationResult(
        MeasurementStatus.VALID,
        demo_measurement,
        calibration_status=INGEST_REFERENCE_PRESENT,
    )
    demo_registry = [
        {
            "sensor_id": "demo-sensor",
            "evidence": {"kind": "ledger_id", "value": "demo-calibration"},
            "calibrated_at": "2026-11-01T00:00:00+00:00",
        }
    ]
    demo_now = "2026-12-01T00:00:00+00:00"
    return assess_calibration_gate(
        demo_measurement, demo_result, demo_registry, demo_now
    )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only calibration gate at the ingest path (review only)"
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Run the built-in SYNTHETIC_TEST_DATA demo",
    )
    args = parser.parse_args(argv)
    if args.self_check:
        report = _self_check_demo()
        report["data_basis"] = "SYNTHETIC_TEST_DATA"
        print(json.dumps(report, ensure_ascii=True, indent=2))
        return 0
    print(json.dumps({"error": "no input mode given; use --self-check"}, ensure_ascii=True))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
