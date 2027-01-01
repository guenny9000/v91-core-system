#!/usr/bin/env python3
"""Tests - Kalibrierungs-Gate am Ingest-Pfad (Issue #419-Rest, REUSE).

Alle Daten sind SYNTHETIC_TEST_DATA; keine reale Messung, keine echte
Kalibrierung. Die Tests pinnen das fail-closed Verhalten: UNKNOWN wird
nie PASS, das Gate schreibt nichts und autorisiert nichts.
"""

import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from calibration_ingest_gate import (  # noqa: E402
    GATE_CALIBRATION_OK,
    GATE_CALIBRATION_STALE,
    GATE_CALIBRATION_UNKNOWN,
    GATE_CALIBRATION_UNPROVEN,
    GATE_MEASUREMENT_NOT_VALID,
    CalibrationGateError,
    assess_calibration_gate,
    main as gate_main,
)
from calibration_status import CalibrationStatusError  # noqa: E402
from measurement_ingest import (  # noqa: E402
    MeasurementStatus,
    RawMeasurement,
    ValidationResult,
)

NOW = "2026-12-01T00:00:00+00:00"

CALIBRATED_ENTRY = [
    {
        "sensor_id": "s1",
        "evidence": {"kind": "ledger_id", "value": "cal-1"},
        "calibrated_at": "2026-11-01T00:00:00+00:00",
    }
]
EXPIRED_ENTRY = [
    {
        "sensor_id": "s1",
        "evidence": {"kind": "ledger_id", "value": "cal-1"},
        "calibrated_at": "2026-11-01T00:00:00+00:00",
        "valid_until": "2026-11-15T00:00:00+00:00",
    }
]
REVIEW_ENTRY = [
    {
        "sensor_id": "s1",
        "evidence": None,
        "calibrated_at": "2026-11-01T00:00:00+00:00",
    }
]


def make_measurement(sensor_id="s1", calibration_ref="ledger::cal-1"):
    return RawMeasurement(
        sensor_id=sensor_id,
        metric="load",
        value=1.5,
        unit="kW",
        timestamp="2026-12-01T00:00:00+00:00",
        source="direct_sensor",
        calibration_ref=calibration_ref,
    )


def make_result(measurement, status=MeasurementStatus.VALID,
                calibration_status="REFERENCE_PRESENT_NOT_VERIFIED", errors=None):
    return ValidationResult(
        status,
        measurement,
        errors=errors or [],
        calibration_status=calibration_status,
    )


def test_calibrated_valid_measurement_is_ok():
    m = make_measurement()
    r = make_result(m)
    out = assess_calibration_gate(m, r, CALIBRATED_ENTRY, NOW)
    assert out["gate"] == GATE_CALIBRATION_OK
    assert out["gate_admissible_as_calibrated"] is True
    assert out["registry_state"] == "CALIBRATED"


def test_unregistered_sensor_stays_unknown():
    m = make_measurement(sensor_id="s2")
    r = make_result(m)
    out = assess_calibration_gate(m, r, CALIBRATED_ENTRY, NOW)
    assert out["gate"] == GATE_CALIBRATION_UNKNOWN
    assert out["gate_admissible_as_calibrated"] is False


def test_expired_calibration_window_is_stale():
    m = make_measurement()
    r = make_result(m)
    out = assess_calibration_gate(m, r, EXPIRED_ENTRY, NOW)
    assert out["gate"] == GATE_CALIBRATION_STALE
    assert out["gate_admissible_as_calibrated"] is False


def test_review_required_registry_is_unproven():
    m = make_measurement()
    r = make_result(m)
    out = assess_calibration_gate(m, r, REVIEW_ENTRY, NOW)
    assert out["gate"] == GATE_CALIBRATION_UNPROVEN


def test_missing_ingest_reference_is_unproven_even_with_registry():
    m = make_measurement(calibration_ref=None)
    r = make_result(m, calibration_status="MISSING_REFERENCE")
    out = assess_calibration_gate(m, r, CALIBRATED_ENTRY, NOW)
    assert out["gate"] == GATE_CALIBRATION_UNPROVEN


def test_quarantine_measurement_dominates_registry():
    m = make_measurement()
    r = make_result(m, status=MeasurementStatus.QUARANTINE,
                    errors=["LOW_DQI"])
    out = assess_calibration_gate(m, r, CALIBRATED_ENTRY, NOW)
    assert out["gate"] == GATE_MEASUREMENT_NOT_VALID


def test_rejected_measurement_dominates_registry():
    m = make_measurement()
    r = make_result(m, status=MeasurementStatus.REJECTED,
                    errors=["value must be numeric"])
    out = assess_calibration_gate(m, r, CALIBRATED_ENTRY, NOW)
    assert out["gate"] == GATE_MEASUREMENT_NOT_VALID


def test_unknown_never_becomes_pass():
    m = make_measurement(sensor_id="s-unknown")
    r = make_result(m)
    gates = [
        assess_calibration_gate(m, r, [], NOW)["gate"],
        assess_calibration_gate(m, r, REVIEW_ENTRY, NOW)["gate"],
    ]
    for gate in gates:
        assert gate != GATE_CALIBRATION_OK


def test_wrong_measurement_type_raises():
    m = make_measurement()
    r = make_result(m)
    with pytest.raises(TypeError):
        assess_calibration_gate({"sensor_id": "s1"}, r, CALIBRATED_ENTRY, NOW)


def test_wrong_result_type_raises():
    m = make_measurement()
    with pytest.raises(TypeError):
        assess_calibration_gate(m, {"status": "VALID"}, CALIBRATED_ENTRY, NOW)


def test_foreign_result_is_rejected():
    m1 = make_measurement()
    m2 = make_measurement(sensor_id="s2")
    r_for_m2 = make_result(m2)
    with pytest.raises(CalibrationGateError):
        assess_calibration_gate(m1, r_for_m2, CALIBRATED_ENTRY, NOW)


def test_invalid_registry_fails_closed_passthrough():
    m = make_measurement()
    r = make_result(m)
    with pytest.raises(CalibrationStatusError):
        assess_calibration_gate(m, r, {"not": "a list"}, NOW)


def test_duplicate_sensor_in_registry_fails_closed():
    m = make_measurement()
    r = make_result(m)
    with pytest.raises(CalibrationStatusError):
        assess_calibration_gate(m, r, CALIBRATED_ENTRY * 2, NOW)


def test_empty_sensor_id_fails_closed():
    m = make_measurement(sensor_id="  ")
    r = make_result(m)
    with pytest.raises(CalibrationGateError):
        assess_calibration_gate(m, r, CALIBRATED_ENTRY, NOW)


def test_result_is_json_serializable_and_review_only():
    m = make_measurement()
    r = make_result(m)
    out = assess_calibration_gate(m, r, CALIBRATED_ENTRY, NOW)
    encoded = json.dumps(out)
    assert "CALIBRATION_GATE_REVIEW_ONLY" in encoded
    assert "honest_limits" in out


def test_self_check_demo_exit_zero_synthetic(capsys):
    rc = gate_main(["--self-check"])
    captured = capsys.readouterr().out
    assert rc == 0
    assert "SYNTHETIC_TEST_DATA" in captured
    assert GATE_CALIBRATION_OK in captured


def test_self_check_demo_is_not_real_measurement(capsys):
    rc = gate_main(["--self-check"])
    captured = capsys.readouterr().out
    assert rc == 0
    payload = json.loads(captured)
    assert payload["data_basis"] == "SYNTHETIC_TEST_DATA"
    assert payload["review_status"] == "CALIBRATION_GATE_REVIEW_ONLY"
