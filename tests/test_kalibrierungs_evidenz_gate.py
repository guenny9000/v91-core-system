"""Tests fuer controller/kalibrierungs_evidenz_gate.py (unittest, stdlib-only)."""
import os
import sys
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controller.calibration_status import CalibrationStatusError
from controller.impact_area_registry import EvidenceBundle
from controller.critical_service_gate import ContinuityCheck
from controller.kalibrierungs_evidenz_gate import (
    NICHT_VERIFIZIERT,
    UNKNOWN,
    VERIFIED_IMPACT,
    ImpactClaim,
    KalibrierungsEvidenzGateError,
    bewerte_impact_claim,
    gate_report,
    main,
)
from controller.measurement_ingest import SensorSpec

CLAIM_TS = "2026-12-20T00:30:00+00:00"

SPECS = {"netzlast_mw": SensorSpec(metric="netzlast_mw", unit="MW", minimum=0.0, maximum=200000.0)}


def entry(**kw):
    base = {
        "sensor_id": "power_meter_1",
        "evidence": "ledger::cal-001",
        "calibrated_at": "2026-12-01T10:00:00+00:00",
        "valid_until": "2027-01-01T00:00:00+00:00",
    }
    base.update(kw)
    return base


def claim(**kw):
    base = {
        "claim_id": "c-1",
        "sensor_id": "power_meter_1",
        "metric": "netzlast_mw",
        "value": 45928.0,
        "unit": "MW",
        "timestamp": CLAIM_TS,
        "calibration_ref": "ledger::cal-001",
        "provenance": "energy-charts.de slot 2026-12-20T00:30Z",
        "uncertainty": 0.5,
    }
    base.update(kw)
    return ImpactClaim(**base)


def continuity_ok():
    return ContinuityCheck(
        service_key="energy",
        change_description="Messung ohne Eingriff",
        responsible="steward",
        method="Kontinuitaets-Nachweis per Erreichbarkeitsprotokoll",
        evidence=EvidenceBundle(
            source="betreiber-log",
            method="Erreichbarkeitsmessung waehrend des Zeitraums",
            period_start="2026-12-20T00:00:00+00:00",
            period_end="2026-12-20T01:00:00+00:00",
            reference="ledger::cont-001",
        ),
    )


class GateTests(unittest.TestCase):
    def test_verified_happy_path(self):
        v = bewerte_impact_claim(claim(), [entry()], SPECS)
        self.assertEqual(v["verdict"], VERIFIED_IMPACT)
        self.assertEqual(v["kalibrierungs_verdict"], "KALIBRIERT")
        self.assertEqual(v["uncertainty"], 0.5)
        self.assertEqual(v["review_status"], "IMPACT_REVIEW_ONLY")

    def test_expired_calibration_at_claim_time(self):
        e = entry(valid_until="2026-12-10T00:00:00+00:00")
        v = bewerte_impact_claim(claim(), [e], SPECS)
        self.assertEqual(v["verdict"], NICHT_VERIFIZIERT)
        self.assertIn("NICHT_KALIBRIERT", v["reason"])

    def test_missing_calibration_ref_stays_unknown(self):
        v = bewerte_impact_claim(claim(calibration_ref=None), [entry()], SPECS)
        self.assertEqual(v["verdict"], UNKNOWN)
        self.assertEqual(v["reason"], "KALIBRIERUNG_MISSING_REFERENCE")

    def test_no_registry_entry_stays_unknown(self):
        v = bewerte_impact_claim(claim(sensor_id="ghost"), [entry()], SPECS)
        self.assertEqual(v["verdict"], UNKNOWN)
        self.assertEqual(v["reason"], "KALIBRIERUNG_KEIN_REGISTEREINTRAG")

    def test_ref_mismatch_not_verified(self):
        v = bewerte_impact_claim(claim(calibration_ref="ledger::cal-999"), [entry()], SPECS)
        self.assertEqual(v["verdict"], NICHT_VERIFIZIERT)
        self.assertIn("REF_MISMATCH", v["reason"])

    def test_missing_provenance_unknown(self):
        v = bewerte_impact_claim(claim(provenance=None), [entry()], SPECS)
        self.assertEqual(v["verdict"], UNKNOWN)
        self.assertEqual(v["reason"], "PROVENIENZ_FEHLT")

    def test_missing_uncertainty_unknown_never_zero(self):
        v = bewerte_impact_claim(claim(uncertainty=None), [entry()], SPECS)
        self.assertEqual(v["verdict"], UNKNOWN)
        self.assertEqual(v["reason"], "UNSICHERHEIT_FEHLT_ODER_UNGUELTIG")
        self.assertNotEqual(v.get("uncertainty"), 0)

    def test_negative_uncertainty_unknown(self):
        v = bewerte_impact_claim(claim(uncertainty=-1.0), [entry()], SPECS)
        self.assertEqual(v["verdict"], UNKNOWN)

    def test_nan_uncertainty_rejected(self):
        v = bewerte_impact_claim(claim(uncertainty=float("nan")), [entry()], SPECS)
        self.assertEqual(v["verdict"], UNKNOWN)

    def test_naive_timestamp_rejected_fail_closed(self):
        with self.assertRaises(KalibrierungsEvidenzGateError):
            bewerte_impact_claim(claim(timestamp="2026-12-20T00:30:00"), [entry()], SPECS)

    def test_malformed_claim_raises(self):
        with self.assertRaises(KalibrierungsEvidenzGateError):
            bewerte_impact_claim("not-a-claim", [entry()], SPECS)
        with self.assertRaises(KalibrierungsEvidenzGateError):
            bewerte_impact_claim(claim(claim_id=""), [entry()], SPECS)

    def test_measurement_out_of_range_not_verified(self):
        v = bewerte_impact_claim(claim(value=999999.0), [entry()], SPECS)
        self.assertEqual(v["verdict"], NICHT_VERIFIZIERT)
        self.assertEqual(v["reason"], "MESSUNG_NICHT_VALID")

    def test_without_specs_measurement_check_skipped_but_gate_runs(self):
        v = bewerte_impact_claim(claim(), [entry()], None)
        self.assertEqual(v["verdict"], VERIFIED_IMPACT)

    def test_workload_denominator_invalid(self):
        v = bewerte_impact_claim(claim(workload_denominator=0), [entry()], SPECS)
        self.assertEqual(v["verdict"], NICHT_VERIFIZIERT)
        self.assertEqual(v["reason"], "WORKLOAD_INVALID_DENOMINATOR")

    def test_workload_denominator_valid_ok(self):
        v = bewerte_impact_claim(claim(workload_denominator=120.0), [entry()], SPECS)
        self.assertEqual(v["verdict"], VERIFIED_IMPACT)
        self.assertEqual(v["workload_denominator"], 120.0)

    def test_critical_supply_without_continuity_blocked(self):
        v = bewerte_impact_claim(claim(affects_critical_service=True), [entry()], SPECS)
        self.assertEqual(v["verdict"], NICHT_VERIFIZIERT)
        self.assertIn("KRITISCHE_VERSORGUNG", v["reason"])

    def test_critical_supply_with_continuity_ok(self):
        v = bewerte_impact_claim(
            claim(affects_critical_service=True, continuity_check=continuity_ok()), [entry()], SPECS
        )
        self.assertEqual(v["verdict"], VERIFIED_IMPACT)
        self.assertEqual(v["continuity_verdict"], "CONTINUITY_BELEGT")

    def test_duplicate_sensor_entries_fail_closed(self):
        with self.assertRaises(KalibrierungsEvidenzGateError):
            bewerte_impact_claim(claim(), [entry(), entry()], SPECS)

    def test_report_requires_all_verified(self):
        good = claim()
        bad = claim(claim_id="c-2", provenance=None)
        r = gate_report([good, bad], [entry()], SPECS)
        self.assertEqual(r["overall_verdict"], NICHT_VERIFIZIERT)
        self.assertEqual(r["verdict_counts"][UNKNOWN], 1)
        self.assertEqual(r["verdict_counts"][VERIFIED_IMPACT], 1)

    def test_report_all_verified(self):
        r = gate_report([claim(), claim(claim_id="c-2")], [entry()], SPECS)
        self.assertEqual(r["overall_verdict"], VERIFIED_IMPACT)

    def test_report_empty_raises(self):
        with self.assertRaises(KalibrierungsEvidenzGateError):
            gate_report([], [entry()], SPECS)

    def test_self_check_pass(self):
        self.assertEqual(main(["--self-check"]), 0)

    def test_unknown_is_never_pass(self):
        v = bewerte_impact_claim(claim(calibration_ref=None), [entry()], SPECS)
        self.assertNotEqual(v["verdict"], VERIFIED_IMPACT)


if __name__ == "__main__":
    unittest.main()
