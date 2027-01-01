#!/usr/bin/env python3
"""V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Read-only measurement audit path (Mess-Audit-Pfad, schema v91.measure-audit.0.1).

Verbindet die vorhandenen Bestandsmodule NUR-LESEND zu einem durchgaengigen
Nachweisweg je Messung (REUSE_BEFORE_BUILD, NO_DUPLICATE_SYSTEMS):
  1. controller/measurement_ingest.py        -> Validierung (VALID/QUARANTINE/REJECTED)
  2. controller/calibration_ingest_gate.py  -> Kalibrierungs-Gate je Messung (#920)
  3. controller/ledger.py                   -> Hash-Kette fuer den Audit-Eintrag

Harte Invarianten (fail-closed):
- UNKNOWN und QUARANTINE werden NIEMALS durch Wiederholung hochgestuft
  (kein Re-Run-Upgrade; jede Messung erzeugt einen NEUEN record_id-Eintrag;
  build_audit_record ist eine reine Funktion ihrer Eingaben).
- promotion_allowed ist nur bei decision=PASS moeglich und dort zusaetzlich
  nur bei origin_mode=LOCAL_CALIBRATED UND verified_by_independent_check.
- Das Schema enthaelt absichtlich KEIN actuator_command-Feld; Steuerpfade
  (Robotik/Relais) brauchen einen eigenen signierten Freigabevertrag
  (GATE != AUTORISIERUNG, DETECTION != AUTHORIZATION).
- CAL_REVOKED oder HASH_CHAIN_BROKEN -> VETO (haertestes Gate zuerst).

Ehrliche Grenzen: kein Sensor-Zugriff, kein Daemon, kein Netz; Schreiben nur
ueber den expliziten append_audit_record auf einem uebergebenen Ledger.
SCRIPTED != RUNNING; AUDIT_RECORD != PRODUKTIONSFREIGABE; WIRKUNG AUSSEN UNKNOWN.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import pathlib
import sys
from datetime import datetime, timezone
from typing import Any, Mapping

_CONTROLLER = pathlib.Path(__file__).resolve().parent
_ROOT = _CONTROLLER.parent
for _p in (str(_ROOT), str(_CONTROLLER)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from measurement_ingest import (  # noqa: E402
    MeasurementStatus,
    PreviousMeasurement,
    RawMeasurement,
    SensorSpec,
    validate_measurement,
)
from calibration_ingest_gate import (  # noqa: E402
    GATE_CALIBRATION_OK,
    GATE_CALIBRATION_STALE,
    GATE_CALIBRATION_UNKNOWN,
    GATE_CALIBRATION_UNPROVEN,
    assess_calibration_gate,
)
from calibration_status import (  # noqa: E402
    CALIBRATED,
    EXPIRED,
    REVIEW_REQUIRED,
    UNKNOWN as REGISTRY_UNKNOWN,
)
from ledger import GENESIS, HashChainLedger  # noqa: E402

SCHEMA_VERSION = "v91.measure-audit.0.1"

ORIGIN_MODES = frozenset({"OFFICIAL_PUBLIC", "LOCAL_CALIBRATED", "SYNTHETIC", "UNKNOWN"})

DECISION_PASS = "PASS"
DECISION_UNKNOWN = "UNKNOWN"
DECISION_QUARANTINE = "QUARANTINE"
DECISION_VETO = "VETO"
DECISION_OK = "OK"

# Fehler- und Statuscodes (Bedeutung/Pflichtaktion: docs/V91-MESS-AUDIT-PFAD.md)
CAL_EXPIRED = "CAL_EXPIRED"
CAL_UNKNOWN = "CAL_UNKNOWN"
CAL_REVOKED = "CAL_REVOKED"
TS_NON_MONOTONIC = "TS_NON_MONOTONIC"
TS_INVALID = "TS_INVALID"
UNIT_MISMATCH = "UNIT_MISMATCH"
ORIGIN_MISSING = "ORIGIN_MISSING"
HASH_CHAIN_BROKEN = "HASH_CHAIN_BROKEN"
ACTUATOR_FIELD_PRESENT = "ACTUATOR_FIELD_PRESENT"
MEASUREMENT_NOT_VALID = "MEASUREMENT_NOT_VALID"

# Der Audit-Pfad ist schreibgeschuetzt: Steuerfelder duerfen nie in einem
# Audit-Record landen (eigener signierter Freigabevertrag noetig).
FORBIDDEN_FIELDS = frozenset({
    "actuator_command", "actuator", "command", "relais", "steuerbefehl",
})

_REGISTRY_STATE_TO_CERT = {
    CALIBRATED: "VALID",
    EXPIRED: "EXPIRED",
    REVIEW_REQUIRED: "UNKNOWN",
    REGISTRY_UNKNOWN: "UNKNOWN",
}


class AuditPathError(ValueError):
    """Eingabe kann nicht ehrlich bewertet werden (fail-closed)."""


def canonical_payload_hash(payload: dict) -> str:
    """Kanonischer SHA-256 ueber die Nutzdaten (sort_keys, kompakt, UTF-8)."""
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _parse_utc(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        raw = value.strip()
        try:
            parsed = datetime.fromisoformat(raw[:-1] + "+00:00" if raw.endswith("Z") else raw)
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _is_sha256_hex(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def _map_validation_errors(errors: list) -> list:
    """Ingest-Fehlertexte auf stabile Audit-Codes mappen (nie stille Umrechnung)."""
    codes: list = []
    for err in errors:
        low = str(err).lower()
        if "unit mismatch" in low and UNIT_MISMATCH not in codes:
            codes.append(UNIT_MISMATCH)
        elif "not later than the previous" in low and TS_NON_MONOTONIC not in codes:
            codes.append(TS_NON_MONOTONIC)
        elif "timestamp" in low and TS_INVALID not in codes:
            codes.append(TS_INVALID)
    if not codes:
        codes.append(MEASUREMENT_NOT_VALID)
    return codes


def _dedupe(items: list) -> list:
    seen: list = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return seen


def build_audit_record(
    *,
    measurement: RawMeasurement,
    specs: Mapping[str, SensorSpec],
    registry_entries: Any,
    now: Any,
    record_id: str,
    adapter_id: str,
    origin_mode: str,
    prev_hash: str = GENESIS,
    expected_prev_hash: str | None = None,
    last_timestamp_utc: str | None = None,
    verified_by_independent_check: bool = False,
    previous: PreviousMeasurement | None = None,
) -> dict:
    """Baut EINEN Audit-Record (rein, fail-closed, ohne Schreiben).

    decision: VETO bei CAL_REVOKED/HASH_CHAIN_BROKEN, sonst QUARANTINE bei
    Mess-/Zeitstempel-Codes, sonst UNKNOWN bei Kalibrierungs-/Herkunft-Codes,
    sonst PASS. promotion_allowed nur bei PASS + LOCAL_CALIBRATED +
    verified_by_independent_check (Selbstauskunft allein genuegt nie).
    """
    if not isinstance(measurement, RawMeasurement):
        raise TypeError("measurement must be RawMeasurement")
    if not isinstance(specs, Mapping):
        raise TypeError("specs must be a mapping of metric -> SensorSpec")
    if not isinstance(registry_entries, list):
        raise TypeError("registry_entries must be a list")
    if not isinstance(record_id, str) or not record_id.strip():
        raise AuditPathError("record_id must be a non-empty string")
    if not isinstance(adapter_id, str):
        raise AuditPathError("adapter_id must be a string")
    if origin_mode not in ORIGIN_MODES:
        raise AuditPathError(f"origin_mode must be one of {sorted(ORIGIN_MODES)}")
    if not _is_sha256_hex(prev_hash):
        raise AuditPathError("prev_hash must be a 64-char hex string")
    if expected_prev_hash is not None and not _is_sha256_hex(expected_prev_hash):
        raise AuditPathError("expected_prev_hash must be a 64-char hex string")
    now_dt = _parse_utc(now)
    if now_dt is None:
        raise AuditPathError("now must be a tz-aware datetime or ISO-8601 string")

    codes: list = []

    # 1. Kettenintegritaet (haertestes Veto)
    if expected_prev_hash is not None and expected_prev_hash != prev_hash:
        codes.append(HASH_CHAIN_BROKEN)

    # 2. Widerruf (Revocation) explizit pruefen; das Bestands-Registry kennt
    #    keinen REVOKED-Zustand, deshalb fail-closed hier nachschalten.
    revoked = any(
        isinstance(entry, dict)
        and entry.get("revoked") is True
        and entry.get("sensor_id") == measurement.sensor_id
        for entry in registry_entries
    )
    if revoked:
        codes.append(CAL_REVOKED)

    # 3. Zeitstempel: Parsebarkeit + Monotonie gegen last_timestamp_utc
    ts = _parse_utc(measurement.timestamp)
    if ts is None:
        codes.append(TS_INVALID)
    elif last_timestamp_utc is not None:
        last = _parse_utc(last_timestamp_utc)
        if last is not None and ts < last:
            codes.append(TS_NON_MONOTONIC)

    # 4. Messvalidierung ueber das Bestandsmodul (REUSE, keine Zweitlogik)
    validation = validate_measurement(measurement, specs, previous)
    if validation.status is not MeasurementStatus.VALID:
        codes.extend(_map_validation_errors(validation.errors))

    # 5. Kalibrierungs-Gate (REUSE #920); das Gate wertet auch bei nicht-VALIDer
    #    Messung den Registry-Zustand aus (Messgate dominiert im Gate selbst),
    #    damit alle Codes gesammelt werden und VETO/QUARANTINE-Reihenfolge greift.
    gate = None
    registry_state = None
    valid_until_utc = None
    gate_out = assess_calibration_gate(
        measurement, validation, registry_entries, now_dt.isoformat()
    )
    gate = gate_out["gate"]
    registry_state = gate_out["registry_state"]
    for entry in registry_entries:
        if isinstance(entry, dict) and entry.get("sensor_id") == measurement.sensor_id:
            valid_until_utc = entry.get("valid_until")
    # Kalibrierungs-Codes aus dem Registry-Zustand (unabhaengig vom Messverdict,
    # damit VETO/QUARANTINE-Reihenfolge alle Codes sieht; das Gate selbst bleibt
    # im Record dokumentiert).
    if registry_state == EXPIRED:
        codes.append(CAL_EXPIRED)
    elif registry_state in (REGISTRY_UNKNOWN, REVIEW_REQUIRED):
        codes.append(CAL_UNKNOWN)
    codes = _dedupe(codes)

    # 6. Herkunft
    if origin_mode == "UNKNOWN" or not adapter_id.strip():
        codes.append(ORIGIN_MISSING)

    # 7. Entscheidung (fail-closed, Reihenfolge wie im Vertrag)
    if CAL_REVOKED in codes or HASH_CHAIN_BROKEN in codes:
        decision = DECISION_VETO
    elif any(c in codes for c in (TS_NON_MONOTONIC, TS_INVALID, UNIT_MISMATCH, MEASUREMENT_NOT_VALID)):
        decision = DECISION_QUARANTINE
    elif codes:
        decision = DECISION_UNKNOWN
    else:
        decision = DECISION_PASS

    # Harte Invariante: nur PASS kann promoten, und nur mit unabhaengiger
    # Pruefung + lokal kalibrierter Herkunft. UNKNOWN/QUARANTINE/VETO nie.
    promotion_allowed = (
        decision == DECISION_PASS
        and origin_mode == "LOCAL_CALIBRATED"
        and verified_by_independent_check is True
    )

    cert_status = _REGISTRY_STATE_TO_CERT.get(registry_state, "UNKNOWN") if registry_state else "UNKNOWN"
    if CAL_REVOKED in codes:
        cert_status = "REVOKED"

    raw_value = measurement.value
    if raw_value is not None and not isinstance(raw_value, (str, int, float, bool)):
        raw_value = repr(raw_value)  # JSON-sicher, unverfaelscht uebernommen

    body: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "record_id": record_id,
        "timestamp_utc": validation.timestamp_utc,
        "claimed_timestamp": measurement.timestamp,
        "source": {
            "adapter_id": adapter_id,
            "sensor_id": measurement.sensor_id,
            "origin_mode": origin_mode,
        },
        "measurement": {
            "metric": measurement.metric,
            "value": raw_value,
            "unit": measurement.unit,
            "status": validation.status.value,
            "normalized_value": validation.normalized_value,
        },
        "calibration": {
            "cert_id": measurement.calibration_ref,
            "registry_state": registry_state,
            "valid_until_utc": valid_until_utc,
            "status": cert_status,
        },
        "gate": {
            "decision": decision,
            "error_codes": codes,
            "promotion_allowed": promotion_allowed,
        },
    }
    audit_meta: dict[str, Any] = {
        "prev_hash": prev_hash,
        "expected_prev_hash": expected_prev_hash,
        "verified_by_independent_check": verified_by_independent_check is True,
        "chain_ok": HASH_CHAIN_BROKEN not in codes,
    }
    payload_for_hash = dict(body)
    payload_for_hash["audit"] = audit_meta
    record = dict(body)
    record["audit"] = dict(audit_meta)
    record["audit"]["payload_sha256"] = canonical_payload_hash(payload_for_hash)
    return record


def verify_audit_record(record: Any, expected_prev_hash: str | None = None) -> dict:
    """Integritaetspruefung eines Audit-Records (reine Funktion, kein Schreiben).

    VETO bei HASH_CHAIN_BROKEN (Payload-Hash oder prev_hash stimmt nicht) und
    bei ACTUATOR_FIELD_PRESENT (Steuerfeld im Audit-Pfad verboten).
    """
    if not isinstance(record, dict):
        raise TypeError("record must be a dict")
    audit = record.get("audit")
    codes: list = []
    forbidden = FORBIDDEN_FIELDS.intersection(record.keys())
    if isinstance(audit, dict):
        forbidden = forbidden | FORBIDDEN_FIELDS.intersection(audit.keys())
    if forbidden:
        codes.append(ACTUATOR_FIELD_PRESENT)
    body = {k: v for k, v in record.items() if k != "audit"}
    if not isinstance(audit, dict) or not _is_sha256_hex(audit.get("payload_sha256")):
        codes.append(HASH_CHAIN_BROKEN)
    else:
        audit_meta = {k: v for k, v in audit.items() if k != "payload_sha256"}
        payload_for_hash = dict(body)
        payload_for_hash["audit"] = audit_meta
        computed = canonical_payload_hash(payload_for_hash)
        if not hmac.compare_digest(str(audit["payload_sha256"]), computed):
            codes.append(HASH_CHAIN_BROKEN)
    if (
        expected_prev_hash is not None
        and isinstance(audit, dict)
        and audit.get("prev_hash") != expected_prev_hash
    ):
        codes.append(HASH_CHAIN_BROKEN)
    codes = _dedupe(codes)
    return {
        "decision": DECISION_VETO if codes else DECISION_OK,
        "error_codes": codes,
        "chain_ok": HASH_CHAIN_BROKEN not in codes,
    }


def append_audit_record(ledger: HashChainLedger, record: dict, timestamp: str | None = None) -> dict:
    """Expliziter, einziger Schreibzugriff: geprueften Record an die Kette anhaengen.

    Verweigert bei VETO (Integritaet/Steuerfeld) fail-closed. Der Ledger-Hash
    (ledger.py, mit Interprozess-Lock) ist die Kette; payload_sha256 im Record
    ist der Nachweis ueber die Nutzdaten des Records selbst.
    """
    if not isinstance(ledger, HashChainLedger):
        raise TypeError("ledger must be a HashChainLedger")
    check = verify_audit_record(record)
    if check["decision"] == DECISION_VETO:
        raise AuditPathError(
            "record failed integrity check; refusing to append: " + ",".join(check["error_codes"])
        )
    payload = {
        "record_type": "MEASUREMENT_AUDIT",
        "schema_version": SCHEMA_VERSION,
        "audit_record": record,
    }
    ts = timestamp or record.get("timestamp_utc") or datetime.now(timezone.utc).isoformat()
    return ledger.append(payload, ts)


def _self_check() -> dict:
    """Demo ausschliesslich mit SYNTHETIC_TEST_DATA (keine reale Messung)."""
    specs = {"load": SensorSpec(metric="load", unit="kW", minimum=0.0, maximum=100.0)}
    measurement = RawMeasurement(
        sensor_id="demo-sensor",
        metric="load",
        value=1.5,
        unit="kW",
        timestamp="2026-12-01T00:00:00+00:00",
        source="synthetic",
        calibration_ref="ledger::demo-calibration",
    )
    registry = [
        {
            "sensor_id": "demo-sensor",
            "evidence": {"kind": "ledger_id", "value": "demo-calibration"},
            "calibrated_at": "2026-11-01T00:00:00+00:00",
        }
    ]
    record = build_audit_record(
        measurement=measurement,
        specs=specs,
        registry_entries=registry,
        now="2026-12-01T00:00:00+00:00",
        record_id="demo-rec-001",
        adapter_id="read-only-adapter-01",
        origin_mode="SYNTHETIC",
        prev_hash=GENESIS,
    )
    record["data_basis"] = "SYNTHETIC_TEST_DATA"
    return record


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only measurement audit path (review only, --self-check demo)"
    )
    parser.add_argument("--self-check", action="store_true",
                        help="print a SYNTHETIC_TEST_DATA demo audit record")
    args = parser.parse_args(argv)
    if args.self_check:
        print(json.dumps(_self_check(), ensure_ascii=True, indent=2, sort_keys=True))
        return 0
    print(json.dumps({"error": "no input mode given; use --self-check"}, ensure_ascii=True))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
