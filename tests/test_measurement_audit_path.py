#!/usr/bin/env python3
"""Tests - Mess-Audit-Pfad (schema v91.measure-audit.0.1, REUSE der Bestandsmodule).

Alle Daten sind SYNTHETIC_TEST_DATA; keine reale Messung, keine echte
Kalibrierung. Die Tests pinnen das fail-closed Verhalten: UNKNOWN wird nie
PASS, VETO dominiert, promotion_allowed nur bei PASS + LOCAL_CALIBRATED +
unabhaengiger Pruefung, kein actuator-Feld, kein Re-Run-Upgrade.

pytest-kompatibel und ohne pytest lauffaehig (Runner unten).
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from measurement_audit_path import (  # noqa: E402
    ACTUATOR_FIELD_PRESENT,
    CAL_EXPIRED,
    CAL_REVOKED,
    CAL_UNKNOWN,
    DECISION_PASS,
    DECISION_QUARANTINE,
    DECISION_UNKNOWN,
    DECISION_VETO,
    GENESIS,
    HASH_CHAIN_BROKEN,
    ORIGIN_MISSING,
    SCHEMA_VERSION,
    TS_INVALID,
    TS_NON_MONOTONIC,
    UNIT_MISMATCH,
    AuditPathError,
    append_audit_record,
    build_audit_record,
    canonical_payload_hash,
    main as audit_main,
    verify_audit_record,
)
from measurement_ingest import (  # noqa: E402
    PreviousMeasurement,
    RawMeasurement,
    SensorSpec,
)
from ledger import HashChainLedger, verify_chain  # noqa: E402

NOW = "2027-01-01T15:00:00+00:00"
PREV_HASH = "a" * 64

SPECS = {"load": SensorSpec(metric="load", unit="kW", minimum=0.0, maximum=100.0)}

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
        "valid_until": "2026-12-15T00:00:00+00:00",
    }
]
BOUNDARY_ENTRY = [
    {
        "sensor_id": "s1",
        "evidence": {"kind": "ledger_id", "value": "cal-1"},
        "calibrated_at": "2026-11-01T00:00:00+00:00",
        "valid_until": NOW,  # exakt jetzt: NICHT abgelaufen (Grenzwert)
    }
]
REVIEW_ENTRY = [
    {
        "sensor_id": "s1",
        "evidence": None,
        "calibrated_at": "2026-11-01T00:00:00+00:00",
    }
]
REVOKED_ENTRY = [
    {
        "sensor_id": "s1",
        "evidence": {"kind": "ledger_id", "value": "cal-1"},
        "calibrated_at": "2026-11-01T00:00:00+00:00",
        "revoked": True,
    }
]


@contextlib.contextmanager
def _raises(exc):
    try:
        yield
    except exc:
        return
    raise AssertionError(f"expected {exc}")


def make_measurement(**kw):
    defaults = dict(
        sensor_id="s1",
        metric="load",
        value=1.5,
        unit="kW",
        timestamp="2027-01-01T15:00:00+00:00",
        source="direct_sensor",
        calibration_ref="ledger::cal-1",
    )
    defaults.update(kw)
    return RawMeasurement(**defaults)


def build(**kw):
    defaults = dict(
        measurement=make_measurement(),
        specs=SPECS,
        registry_entries=CALIBRATED_ENTRY,
        now=NOW,
        record_id="rec-001",
        adapter_id="ro-adapter-01",
        origin_mode="LOCAL_CALIBRATED",
        prev_hash=PREV_HASH,
        verified_by_independent_check=True,
    )
    defaults.update(kw)
    return build_audit_record(**defaults)


def test_pass_promotes_with_local_calibrated_and_independent_check():
    rec = build()
    assert rec["gate"]["decision"] == DECISION_PASS
    assert rec["gate"]["error_codes"] == []
    assert rec["gate"]["promotion_allowed"] is True
    assert rec["schema_version"] == SCHEMA_VERSION
    assert rec["calibration"]["status"] == "VALID"


def test_pass_without_independent_check_blocks_promotion():
    rec = build(verified_by_independent_check=False)
    assert rec["gate"]["decision"] == DECISION_PASS
    assert rec["gate"]["promotion_allowed"] is False


def test_synthetic_origin_never_promotes():
    rec = build(origin_mode="SYNTHETIC")
    assert rec["gate"]["decision"] == DECISION_PASS
    assert rec["gate"]["promotion_allowed"] is False


def test_official_public_never_promotes():
    rec = build(origin_mode="OFFICIAL_PUBLIC")
    assert rec["gate"]["promotion_allowed"] is False


def test_unknown_origin_is_unknown_with_origin_missing():
    rec = build(origin_mode="UNKNOWN")
    assert rec["gate"]["decision"] == DECISION_UNKNOWN
    assert ORIGIN_MISSING in rec["gate"]["error_codes"]
    assert rec["gate"]["promotion_allowed"] is False


def test_empty_adapter_id_is_origin_missing():
    rec = build(adapter_id="   ")
    assert rec["gate"]["decision"] == DECISION_UNKNOWN
    assert ORIGIN_MISSING in rec["gate"]["error_codes"]


def test_unit_mismatch_is_quarantine():
    rec = build(measurement=make_measurement(unit="K"))
    assert rec["gate"]["decision"] == DECISION_QUARANTINE
    assert UNIT_MISMATCH in rec["gate"]["error_codes"]
    assert rec["gate"]["promotion_allowed"] is False


def test_out_of_range_is_quarantine():
    rec = build(measurement=make_measurement(value=9999.0))
    assert rec["gate"]["decision"] == DECISION_QUARANTINE
    assert rec["gate"]["promotion_allowed"] is False


def test_non_monotonic_against_last_timestamp_is_quarantine():
    rec = build(last_timestamp_utc="2027-01-01T16:00:00+00:00")
    assert rec["gate"]["decision"] == DECISION_QUARANTINE
    assert TS_NON_MONOTONIC in rec["gate"]["error_codes"]


def test_non_monotonic_via_previous_is_quarantine():
    prev = PreviousMeasurement(value=1.0, timestamp="2027-01-01T15:30:00+00:00")
    rec = build(previous=prev)
    assert rec["gate"]["decision"] == DECISION_QUARANTINE
    assert TS_NON_MONOTONIC in rec["gate"]["error_codes"]


def test_invalid_timestamp_is_quarantine():
    rec = build(measurement=make_measurement(timestamp="kein-timestamp"))
    assert rec["gate"]["decision"] == DECISION_QUARANTINE
    assert TS_INVALID in rec["gate"]["error_codes"]


def test_expired_calibration_is_unknown_cal_expired():
    rec = build(registry_entries=EXPIRED_ENTRY)
    assert rec["gate"]["decision"] == DECISION_UNKNOWN
    assert CAL_EXPIRED in rec["gate"]["error_codes"]
    assert rec["calibration"]["status"] == "EXPIRED"
    assert rec["gate"]["promotion_allowed"] is False


def test_boundary_valid_until_equal_now_is_not_expired():
    rec = build(registry_entries=BOUNDARY_ENTRY)
    assert rec["gate"]["decision"] == DECISION_PASS
    assert CAL_EXPIRED not in rec["gate"]["error_codes"]


def test_unregistered_sensor_is_cal_unknown():
    rec = build(measurement=make_measurement(sensor_id="s-unbekannt"))
    assert rec["gate"]["decision"] == DECISION_UNKNOWN
    assert CAL_UNKNOWN in rec["gate"]["error_codes"]
    assert rec["gate"]["promotion_allowed"] is False


def test_review_required_is_cal_unknown():
    rec = build(registry_entries=REVIEW_ENTRY)
    assert rec["gate"]["decision"] == DECISION_UNKNOWN
    assert CAL_UNKNOWN in rec["gate"]["error_codes"]


def test_revoked_is_veto():
    rec = build(registry_entries=REVOKED_ENTRY)
    assert rec["gate"]["decision"] == DECISION_VETO
    assert CAL_REVOKED in rec["gate"]["error_codes"]
    assert rec["calibration"]["status"] == "REVOKED"
    assert rec["gate"]["promotion_allowed"] is False


def test_hash_chain_broken_is_veto():
    rec = build(prev_hash=PREV_HASH, expected_prev_hash="b" * 64)
    assert rec["gate"]["decision"] == DECISION_VETO
    assert HASH_CHAIN_BROKEN in rec["gate"]["error_codes"]
    assert rec["audit"]["chain_ok"] is False


def test_veto_dominates_other_codes():
    rec = build(
        measurement=make_measurement(unit="K"),
        registry_entries=EXPIRED_ENTRY,
        prev_hash=PREV_HASH,
        expected_prev_hash="b" * 64,
    )
    assert rec["gate"]["decision"] == DECISION_VETO
    assert HASH_CHAIN_BROKEN in rec["gate"]["error_codes"]
    assert CAL_EXPIRED in rec["gate"]["error_codes"]
    assert UNIT_MISMATCH in rec["gate"]["error_codes"]


def test_verify_detects_tampered_payload():
    rec = build()
    tampered = json.loads(json.dumps(rec))
    tampered["measurement"]["value"] = 99.9
    check = verify_audit_record(tampered)
    assert check["decision"] == DECISION_VETO
    assert HASH_CHAIN_BROKEN in check["error_codes"]


def test_verify_detects_prev_hash_mismatch():
    rec = build()
    check = verify_audit_record(rec, expected_prev_hash="c" * 64)
    assert check["decision"] == DECISION_VETO
    assert HASH_CHAIN_BROKEN in check["error_codes"]


def test_verify_clean_record_is_ok():
    rec = build()
    check = verify_audit_record(rec, expected_prev_hash=PREV_HASH)
    assert check["decision"] == "OK"
    assert check["chain_ok"] is True


def test_no_rerun_upgrade_unknown_stays_unknown():
    rec1 = build(registry_entries=REVIEW_ENTRY, record_id="rec-x")
    rec2 = build(registry_entries=REVIEW_ENTRY, record_id="rec-x")
    assert rec1["gate"]["decision"] == DECISION_UNKNOWN
    assert rec2["gate"]["decision"] == DECISION_UNKNOWN
    assert rec1["gate"]["promotion_allowed"] is False
    assert rec2["gate"]["promotion_allowed"] is False
    # reine Funktion: gleiche Eingaben -> byte-identischer Record
    assert canonical_payload_hash({k: v for k, v in rec1.items() if k != "audit"}) == \
        canonical_payload_hash({k: v for k, v in rec2.items() if k != "audit"})


def test_no_actuator_field_in_record_and_verify_vetoes_it():
    rec = build()
    assert not any(k in rec for k in ("actuator_command", "actuator", "command"))
    assert not any(k in rec["audit"] for k in ("actuator_command", "actuator", "command"))
    injected = json.loads(json.dumps(rec))
    injected["actuator_command"] = {"relais": 1}
    check = verify_audit_record(injected)
    assert check["decision"] == DECISION_VETO
    assert ACTUATOR_FIELD_PRESENT in check["error_codes"]


def test_record_is_json_serializable_and_deterministic():
    rec1 = build()
    rec2 = build()
    assert json.dumps(rec1, sort_keys=True) == json.dumps(rec2, sort_keys=True)
    assert rec1["audit"]["payload_sha256"] == rec2["audit"]["payload_sha256"]
    assert len(rec1["audit"]["payload_sha256"]) == 64


def test_ledger_append_chains_and_verifies():
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "audit.jsonl")
        ledger = HashChainLedger(path)
        rec1 = build(record_id="rec-l1")
        rec2 = build(record_id="rec-l2", prev_hash=ledger.head)
        e1 = append_audit_record(ledger, rec1, timestamp="2027-01-01T15:00:00Z")
        e2 = append_audit_record(ledger, rec2, timestamp="2027-01-01T15:15:00Z")
        assert e1["prev_hash"] == GENESIS
        assert e2["prev_hash"] == e1["hash"]
        report = verify_chain(path)
        assert report["chain_valid"] is True
        assert report["records_checked"] == 2


def test_append_refuses_tampered_record():
    with tempfile.TemporaryDirectory() as tmp:
        ledger = HashChainLedger(os.path.join(tmp, "audit.jsonl"))
        rec = build()
        rec["measurement"]["value"] = 42.0  # Tamper nach dem Bau
        with _raises(AuditPathError):
            append_audit_record(ledger, rec)


def test_wrong_types_fail_closed():
    with _raises(TypeError):
        build(measurement={"sensor_id": "s1"})
    with _raises(TypeError):
        build(specs=["load"])
    with _raises(TypeError):
        build(registry_entries={"not": "a list"})
    with _raises(AuditPathError):
        build(record_id="  ")
    with _raises(AuditPathError):
        build(origin_mode="FREEFORM")
    with _raises(AuditPathError):
        build(prev_hash="zu-kurz")
    with _raises(AuditPathError):
        build(now="naiv-ohne-tz")


def test_self_check_exit_zero_synthetic():
    buf = io.StringIO()
    old = sys.stdout
    try:
        sys.stdout = buf
        rc = audit_main(["--self-check"])
    finally:
        sys.stdout = old
    assert rc == 0
    payload = json.loads(buf.getvalue())
    assert payload["data_basis"] == "SYNTHETIC_TEST_DATA"
    assert payload["gate"]["decision"] == DECISION_PASS
    assert payload["gate"]["promotion_allowed"] is False  # SYNTHETIC != promotable


def _run_all():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
    print("\n%d audit-path tests passed" % len(tests))


if __name__ == "__main__":
    _run_all()
