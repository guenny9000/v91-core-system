"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Kalibrierungs-Evidenz-Gate (Issue #857):
Gate, das entscheidet, ob ein gemeldeter Impact-Claim als
VERIFIED_IMPACT gelten darf. Voraussetzung (ALLES, sonst kein
VERIFIED): pro Sensor eine gueltige Kalibrierungs-Referenz mit
Gueltigkeitsfenster (REUSE kalibrierungs_bruecke.bewerte_kalibrierung
-> calibration_status.evaluate_sensor, ausgewertet ZUM ZEITPUNKT DER
MESSUNG, abgelaufen = nicht kalibriert), eine Provenienz-Angabe und
eine explizite endliche Unsicherheit. Fehlt etwas, bleibt der Claim
UNKNOWN bzw. NICHT_VERIFIZIERT - fehlende Unsicherheit wird NIEMALS
als 0 behandelt (UNKNOWN != PASS, KEINE_IMPUTATION).

Zusatz-Gates (Issue #857): Workload-Nenner (falls angegeben: endlich
und > 0, sonst NICHT_VERIFIZIERT) und Sicherheits-Gate fuer kritische
Versorgung (REUSE critical_service_gate: Claim, der einen kritischen
Dienst betrifft, braucht CONTINUITY_BELEGT, sonst NICHT_VERIFIZIERT).

Ehrliche Grenzen:
- VERIFIED_IMPACT != WIRKUNG_AUSSEN: strukturelles Gate, keine
  Realwirkung; WIRKUNG AUSSEN bleibt UNKNOWN bis echte Baselines.
- GATE != KALIBRIERUNG: der physische Abgleich gegen Referenzgeraete
  bleibt Betreiber-Arbeit vor Ort (REGISTRY != KALIBRIERUNG).
- ANNOTATION != DEGRADATION: der Ingest-Status der Messung wird nicht
  veraendert; das Gate annotiert nur.
- Kein Daemon, keine Netzwerk-Calls, keine Sensoraenderung, keine
  Abschaltung. SCRIPTED != RUNNING. Read-only pilot.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import pathlib
import sys
from dataclasses import dataclass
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

from controller.calibration_status import CalibrationStatusError  # noqa: E402
from controller.critical_service_gate import (  # noqa: E402
    ContinuityCheck,
    VERDICT_CONTINUITY_BELEGT,
    evaluate_continuity,
)
from controller.kalibrierungs_bruecke import (  # noqa: E402
    KALIBRIERT,
    bewerte_kalibrierung,
)
from controller.measurement_ingest import (  # noqa: E402
    MeasurementStatus,
    RawMeasurement,
    SensorSpec,
    validate_measurement,
)

VERIFIED_IMPACT = "VERIFIED_IMPACT"
NICHT_VERIFIZIERT = "NICHT_VERIFIZIERT"
UNKNOWN = "UNKNOWN"
REVIEW_STATUS = "IMPACT_REVIEW_ONLY"
SCHEMA = "v91.kalibrierungs_evidenz_gate.v1"

_HONEST_LIMITS = [
    "VERIFIED_IMPACT != WIRKUNG_AUSSEN: structural gate only, no real-world effect proven",
    "GATE != KALIBRIERUNG: physical comparison against reference devices remains operator work",
    "UNKNOWN is never PASS: missing calibration, provenance or uncertainty blocks verification",
    "Missing uncertainty is never treated as 0 (KEINE_IMPUTATION)",
    "ANNOTATION != DEGRADATION: the measurement ingest status is never changed",
]


class KalibrierungsEvidenzGateError(ValueError):
    """Eingabe kann nicht ehrlich ausgewertet werden (fail-closed)."""


@dataclass(frozen=True)
class ImpactClaim:
    """EIN gemeldeter Impact-Claim mit allen Pflichtangaben des Gates."""

    claim_id: str
    sensor_id: str
    metric: str
    value: object
    unit: str
    timestamp: str
    calibration_ref: Optional[str] = None
    provenance: Optional[str] = None
    uncertainty: Optional[float] = None
    workload_denominator: Optional[float] = None
    affects_critical_service: bool = False
    continuity_check: Optional[ContinuityCheck] = None


def _parse_claim_timestamp(value: Any) -> datetime.datetime:
    if not isinstance(value, str) or not value.strip():
        raise KalibrierungsEvidenzGateError("timestamp must be a non-empty ISO-8601 string")
    try:
        parsed = datetime.datetime.fromisoformat(value.strip())
    except ValueError as exc:
        raise KalibrierungsEvidenzGateError(f"timestamp is not ISO-8601: {value}") from exc
    if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
        raise KalibrierungsEvidenzGateError("timestamp must be timezone-aware; naive timestamps are rejected")
    return parsed


def _finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        result = float(value)
    except (OverflowError, TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _claim_from_dict(data: Any) -> ImpactClaim:
    if not isinstance(data, dict):
        raise KalibrierungsEvidenzGateError("claim must be a JSON object")
    claim_id = data.get("claim_id")
    if not isinstance(claim_id, str) or not claim_id.strip():
        raise KalibrierungsEvidenzGateError("claim_id needs a non-empty name")
    sensor_id = data.get("sensor_id")
    if not isinstance(sensor_id, str) or not sensor_id.strip():
        raise KalibrierungsEvidenzGateError("sensor_id needs a non-empty name")
    metric = data.get("metric")
    if not isinstance(metric, str) or not metric.strip():
        raise KalibrierungsEvidenzGateError("metric needs a non-empty name")
    unit = data.get("unit")
    if not isinstance(unit, str) or not unit.strip():
        raise KalibrierungsEvidenzGateError("unit needs a non-empty name")
    affects = data.get("affects_critical_service", False)
    if not isinstance(affects, bool):
        raise KalibrierungsEvidenzGateError("affects_critical_service must be a boolean")
    continuity_raw = data.get("continuity_check")
    continuity_check: Optional[ContinuityCheck] = None
    if continuity_raw is not None:
        if not isinstance(continuity_raw, dict):
            raise KalibrierungsEvidenzGateError("continuity_check must be an object")
        evidence_raw = continuity_raw.get("evidence")
        if not isinstance(evidence_raw, dict):
            raise KalibrierungsEvidenzGateError("continuity_check.evidence must be an object")
        from controller.impact_area_registry import EvidenceBundle  # noqa: E402

        try:
            evidence = EvidenceBundle(
                source=str(evidence_raw.get("source", "")),
                method=str(evidence_raw.get("method", "")),
                period_start=str(evidence_raw.get("period_start", "")),
                period_end=str(evidence_raw.get("period_end", "")),
                reference=str(evidence_raw.get("reference", "")),
            )
        except TypeError as exc:
            raise KalibrierungsEvidenzGateError(f"continuity_check.evidence malformed: {exc}") from exc
        continuity_check = ContinuityCheck(
            service_key=str(continuity_raw.get("service_key", "")),
            change_description=str(continuity_raw.get("change_description", "")),
            responsible=str(continuity_raw.get("responsible", "")),
            method=str(continuity_raw.get("method", "")),
            evidence=evidence,
        )
    return ImpactClaim(
        claim_id=claim_id.strip(),
        sensor_id=sensor_id.strip(),
        metric=metric.strip(),
        value=data.get("value"),
        unit=unit.strip(),
        timestamp=str(data.get("timestamp", "")),
        calibration_ref=data.get("calibration_ref"),
        provenance=data.get("provenance"),
        uncertainty=data.get("uncertainty"),
        workload_denominator=data.get("workload_denominator"),
        affects_critical_service=affects,
        continuity_check=continuity_check,
    )


def bewerte_impact_claim(
    claim: ImpactClaim,
    entries: Any,
    specs: Optional[Mapping[str, SensorSpec]] = None,
) -> Dict[str, Any]:
    """EIN pruefbares Gate-Verdict fuer einen Impact-Claim (fail-closed)."""
    if not isinstance(claim, ImpactClaim):
        raise KalibrierungsEvidenzGateError("claim must be an ImpactClaim")
    for field_name in ("claim_id", "sensor_id", "metric", "unit"):
        field_value = getattr(claim, field_name)
        if not isinstance(field_value, str) or not field_value.strip():
            raise KalibrierungsEvidenzGateError(f"{field_name} needs a non-empty name")
    claim_time = _parse_claim_timestamp(claim.timestamp)

    result: Dict[str, Any] = {
        "schema": SCHEMA,
        "claim_id": claim.claim_id,
        "sensor_id": claim.sensor_id,
        "review_status": REVIEW_STATUS,
        "honest_limits": list(_HONEST_LIMITS),
    }

    # 1) Kalibrierungs-Gate ZUM ZEITPUNKT DER MESSUNG (abgelaufen zaehlt nicht).
    try:
        calib = bewerte_kalibrierung(claim.sensor_id, claim.calibration_ref, entries, claim_time)
    except CalibrationStatusError as exc:
        raise KalibrierungsEvidenzGateError(str(exc)) from exc
    result["kalibrierungs_verdict"] = calib["verdict"]
    if calib["verdict"] == UNKNOWN:
        result.update({"verdict": UNKNOWN, "reason": f"KALIBRIERUNG_{calib.get('reason', 'UNKNOWN')}"})
        return result
    if calib["verdict"] != KALIBRIERT:
        result.update({"verdict": NICHT_VERIFIZIERT, "reason": f"KALIBRIERUNG_{calib['verdict']}"})
        return result

    # 2) Messwert selbst muss gueltig sein (REUSE validate_measurement).
    if specs is not None:
        measurement = RawMeasurement(
            sensor_id=claim.sensor_id,
            metric=claim.metric,
            value=claim.value,
            unit=claim.unit,
            timestamp=claim.timestamp,
            calibration_ref=claim.calibration_ref,
        )
        validation = validate_measurement(measurement, specs)
        result["mess_status"] = validation.status.value
        if validation.status != MeasurementStatus.VALID:
            result.update({"verdict": NICHT_VERIFIZIERT, "reason": "MESSUNG_NICHT_VALID"})
            return result

    # 3) Provenienz: Pflicht, fehlt -> UNKNOWN (nie erfinden).
    if not isinstance(claim.provenance, str) or not claim.provenance.strip():
        result.update({"verdict": UNKNOWN, "reason": "PROVENIENZ_FEHLT"})
        return result
    result["provenance"] = claim.provenance.strip()

    # 4) Unsicherheit: explizit, endlich, >= 0. Fehlt -> UNKNOWN, NIEMALS 0-Ersatz.
    uncertainty = _finite_number(claim.uncertainty)
    if uncertainty is None or uncertainty < 0:
        result.update({"verdict": UNKNOWN, "reason": "UNSICHERHEIT_FEHLT_ODER_UNGUELTIG"})
        return result
    result["uncertainty"] = uncertainty

    # 5) Workload-Nenner (optional, aber wenn angegeben: endlich und > 0).
    if claim.workload_denominator is not None:
        denominator = _finite_number(claim.workload_denominator)
        if denominator is None or denominator <= 0:
            result.update({"verdict": NICHT_VERIFIZIERT, "reason": "WORKLOAD_INVALID_DENOMINATOR"})
            return result
        result["workload_denominator"] = denominator

    # 6) Sicherheits-Gate kritische Versorgung (REUSE critical_service_gate).
    if claim.affects_critical_service:
        if claim.continuity_check is None:
            result.update({"verdict": NICHT_VERIFIZIERT, "reason": "KRITISCHE_VERSORGUNG_OHNE_CONTINUITY_NACHWEIS"})
            return result
        continuity = evaluate_continuity(claim.continuity_check)
        result["continuity_verdict"] = continuity["verdict"]
        if continuity["verdict"] != VERDICT_CONTINUITY_BELEGT:
            result.update({"verdict": NICHT_VERIFIZIERT, "reason": "KRITISCHE_VERSORGUNG_CONTINUITY_NICHT_BELEGT"})
            return result

    result.update({"verdict": VERIFIED_IMPACT, "reason": "ALLE_GATES_BESTANDEN"})
    return result


def gate_report(claims: Any, entries: Any, specs: Optional[Mapping[str, SensorSpec]] = None) -> Dict[str, Any]:
    """Sammel-Gate: VERIFIED_IMPACT_ALL nur wenn ALLE Claims verifiziert.

    Ein einziger UNKNOWN oder NICHT_VERIFIZIERT macht das Gesamt-Verdict
    NICHT_VERIFIZIERT_ALL bzw. behaelt UNKNOWN sichtbar (UNKNOWN != PASS).
    """
    if not isinstance(claims, list) or not claims:
        raise KalibrierungsEvidenzGateError("claims must be a non-empty list")
    results: List[Dict[str, Any]] = []
    counts = {VERIFIED_IMPACT: 0, NICHT_VERIFIZIERT: 0, UNKNOWN: 0}
    for raw in claims:
        claim = raw if isinstance(raw, ImpactClaim) else _claim_from_dict(raw)
        verdict = bewerte_impact_claim(claim, entries, specs)
        counts[verdict["verdict"]] = counts.get(verdict["verdict"], 0) + 1
        results.append(verdict)
    overall = VERIFIED_IMPACT if counts[VERIFIED_IMPACT] == len(results) else NICHT_VERIFIZIERT
    return {
        "schema": SCHEMA,
        "overall_verdict": overall,
        "verdict_counts": counts,
        "results": results,
        "honest_limits": list(_HONEST_LIMITS),
    }


def _self_check() -> int:
    entries = [
        {
            "sensor_id": "power_meter_1",
            "evidence": "ledger::cal-001",
            "calibrated_at": "2026-12-01T10:00:00+00:00",
            "valid_until": "2027-01-01T00:00:00+00:00",
        }
    ]
    claim = ImpactClaim(
        claim_id="fixture-1",
        sensor_id="power_meter_1",
        metric="netzlast_mw",
        value=45928.0,
        unit="MW",
        timestamp="2026-12-20T00:30:00+00:00",
        calibration_ref="ledger::cal-001",
        provenance="energy-charts.de API slot 2026-12-20T00:30Z",
        uncertainty=0.5,
    )
    verdict = bewerte_impact_claim(claim, entries)
    ok = verdict["verdict"] == VERIFIED_IMPACT
    print(json.dumps({"self_check": "PASS" if ok else "FAIL", "verdict": verdict}, ensure_ascii=True))
    return 0 if ok else 1


def _specs_from_dict(raw: Any) -> Dict[str, SensorSpec]:
    if not isinstance(raw, dict):
        raise KalibrierungsEvidenzGateError("specs must be an object")
    specs: Dict[str, SensorSpec] = {}
    for metric, spec in raw.items():
        if not isinstance(spec, dict):
            raise KalibrierungsEvidenzGateError(f"spec for {metric} must be an object")
        try:
            specs[metric] = SensorSpec(
                metric=metric,
                unit=str(spec.get("unit", "")),
                minimum=float(spec.get("minimum")),
                maximum=float(spec.get("maximum")),
            )
        except (TypeError, ValueError) as exc:
            raise KalibrierungsEvidenzGateError(f"spec for {metric} invalid: {exc}") from exc
    return specs


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fail-closed calibration evidence gate for impact claims (review only)"
    )
    parser.add_argument("--self-check", action="store_true", help="synthetic fixture, no real data")
    parser.add_argument("input", nargs="?", help="JSON file {'claims': [...], 'entries': [...], 'specs': {...}} or '-' for stdin")
    args = parser.parse_args(argv)
    if args.self_check:
        return _self_check()
    if not args.input:
        parser.error("input required unless --self-check")
    try:
        raw = sys.stdin.read() if args.input == "-" else open(args.input, "r", encoding="utf-8").read()
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise KalibrierungsEvidenzGateError("input must be a JSON object")
        specs = _specs_from_dict(data["specs"]) if data.get("specs") is not None else None
        report = gate_report(data.get("claims", []), data.get("entries", []), specs)
    except (KalibrierungsEvidenzGateError, CalibrationStatusError, ValueError, TypeError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=True))
        return 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if report["overall_verdict"] == VERIFIED_IMPACT else 1


if __name__ == "__main__":
    raise SystemExit(main())
