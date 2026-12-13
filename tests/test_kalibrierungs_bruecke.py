"""Tests fuer controller/kalibrierungs_bruecke.py (unittest, stdlib-only)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controller.calibration_status import CalibrationStatusError
from controller.kalibrierungs_bruecke import (
    KALIBRIERT,
    NICHT_KALIBRIERT,
    REF_MISMATCH,
    UNKNOWN,
    bewerte_kalibrierung,
    ergaenze_validation,
    main,
)
from controller.measurement_ingest import RawMeasurement, SensorSpec, MeasurementStatus

NOW = "2026-12-13T18:00:00+00:00"
NOW_DT = datetime(2026, 12, 13, 18, 0, 0, tzinfo=timezone.utc)


def entry(**kw):
    base = {
        "sensor_id": "power_meter_1",
        "evidence": "ledger::cal-001",
        "calibrated_at": "2026-12-01T10:00:00+00:00",
    }
    base.update(kw)
    return base


SPECS = {"netzlast_mw": SensorSpec(metric="netzlast_mw", unit="MW", minimum=0.0, maximum=200000.0)}


class BewerteTests(unittest.TestCase):
    def test_calibrated_string_ref_match(self):
        v = bewerte_kalibrierung("power_meter_1", "ledger::cal-001", [entry()], NOW)
        self.assertEqual(v["verdict"], KALIBRIERT)
        self.assertEqual(v["review_status"], "CALIBRATION_REVIEW_ONLY")

    def test_calibrated_dict_evidence_match(self):
        e = entry(evidence={"kind": "ledger_id", "value": "ledger::cal-001"})
        v = bewerte_kalibrierung("power_meter_1", "ledger::cal-001", [e], NOW)
        self.assertEqual(v["verdict"], KALIBRIERT)

    def test_ref_mismatch(self):
        v = bewerte_kalibrierung("power_meter_1", "ledger::cal-999", [entry()], NOW)
        self.assertEqual(v["verdict"], REF_MISMATCH)

    def test_expired_entry_not_calibrated(self):
        e = entry(valid_until="2026-12-10T00:00:00+00:00")
        v = bewerte_kalibrierung("power_meter_1", "ledger::cal-001", [e], NOW)
        self.assertEqual(v["verdict"], NICHT_KALIBRIERT)
        self.assertIn("EXPIRED", v["reason"])

    def test_review_required_entry_not_calibrated(self):
        e = {"sensor_id": "power_meter_1", "calibrated_at": "2026-12-01T10:00:00+00:00"}
        v = bewerte_kalibrierung("power_meter_1", "ledger::cal-001", [e], NOW)
        self.assertEqual(v["verdict"], NICHT_KALIBRIERT)
        self.assertIn("REVIEW_REQUIRED", v["reason"])

    def test_no_entry_unknown(self):
        v = bewerte_kalibrierung("ghost_sensor", "ledger::cal-001", [entry()], NOW)
        self.assertEqual(v["verdict"], UNKNOWN)
        self.assertEqual(v["reason"], "KEIN_REGISTEREINTRAG")

    def test_missing_ref_unknown(self):
        v = bewerte_kalibrierung("power_meter_1", None, [entry()], NOW)
        self.assertEqual(v["verdict"], UNKNOWN)
        self.assertEqual(v["reason"], "MISSING_REFERENCE")
        v2 = bewerte_kalibrierung("power_meter_1", "   ", [entry()], NOW)
        self.assertEqual(v2["verdict"], UNKNOWN)

    def test_naive_now_rejected(self):
        with self.assertRaises(CalibrationStatusError):
            bewerte_kalibrierung("power_meter_1", "ledger::cal-001", [entry()], "2026-12-13T18:00:00")

    def test_datetime_now_accepted(self):
        v = bewerte_kalibrierung("power_meter_1", "ledger::cal-001", [entry()], NOW_DT)
        self.assertEqual(v["verdict"], KALIBRIERT)

    def test_entries_not_list_rejected(self):
        with self.assertRaises(CalibrationStatusError):
            bewerte_kalibrierung("power_meter_1", "ledger::cal-001", "nope", NOW)

    def test_duplicate_sensor_rejected(self):
        with self.assertRaises(CalibrationStatusError):
            bewerte_kalibrierung("power_meter_1", "ledger::cal-001", [entry(), entry()], NOW)

    def test_bad_sensor_id_rejected(self):
        with self.assertRaises(CalibrationStatusError):
            bewerte_kalibrierung("  ", "ledger::cal-001", [entry()], NOW)
        with self.assertRaises(CalibrationStatusError):
            bewerte_kalibrierung(42, "ledger::cal-001", [entry()], NOW)

    def test_non_string_ref_rejected(self):
        with self.assertRaises(CalibrationStatusError):
            bewerte_kalibrierung("power_meter_1", 123, [entry()], NOW)

    def test_honest_limits_present(self):
        v = bewerte_kalibrierung("power_meter_1", "ledger::cal-001", [entry()], NOW)
        self.assertTrue(any("KALIBRIERT != ACCURATE" in h for h in v["honest_limits"]))


class BrueckeIntegrationTests(unittest.TestCase):
    def _measurement(self, ref):
        return RawMeasurement(
            sensor_id="power_meter_1",
            metric="netzlast_mw",
            value=46589.0,
            unit="MW",
            timestamp="2026-12-13T01:00:00+00:00",
            calibration_ref=ref,
        )

    def test_valid_measurement_annotated_but_not_degraded(self):
        res = ergaenze_validation(self._measurement("ledger::cal-001"), SPECS, [entry()], NOW)
        self.assertEqual(res.status, MeasurementStatus.VALID)
        self.assertEqual(res.kalibrierungs_verdict, KALIBRIERT)

    def test_valid_measurement_with_mismatch_annotated(self):
        res = ergaenze_validation(self._measurement("ledger::cal-999"), SPECS, [entry()], NOW)
        self.assertEqual(res.status, MeasurementStatus.VALID)
        self.assertEqual(res.kalibrierungs_verdict, REF_MISMATCH)

    def test_quarantine_measurement_keeps_quarantine(self):
        bad = RawMeasurement(
            sensor_id="power_meter_1", metric="netzlast_mw", value=999.9, unit="MW",
            timestamp="2026-12-13T01:00:00+00:00", calibration_ref="ledger::cal-001",
        )
        res = ergaenze_validation(bad, SPECS, [entry()], NOW)
        self.assertEqual(res.status, MeasurementStatus.QUARANTINE)
        self.assertEqual(res.kalibrierungs_verdict, KALIBRIERT)


class CliTests(unittest.TestCase):
    def _run(self, args, payload=None):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env = dict(os.environ, PYTHONPATH=root)
        if payload is None:
            return subprocess.run(
                [sys.executable, os.path.join(root, "controller", "kalibrierungs_bruecke.py")] + args,
                capture_output=True, text=True, env=env)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
            json.dump(payload, fh)
            name = fh.name
        try:
            return subprocess.run(
                [sys.executable, os.path.join(root, "controller", "kalibrierungs_bruecke.py"), name],
                capture_output=True, text=True, env=env)
        finally:
            os.unlink(name)

    def test_self_check_exit_0(self):
        proc = self._run(["--self-check"])
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("PASS", proc.stdout)

    def test_exit_0_calibrated(self):
        proc = self._run([], {"sensor_id": "power_meter_1", "calibration_ref": "ledger::cal-001",
                              "entries": [entry()], "now": NOW})
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn(KALIBRIERT, proc.stdout)

    def test_exit_1_unknown(self):
        proc = self._run([], {"sensor_id": "ghost", "calibration_ref": "ledger::cal-001",
                              "entries": [entry()], "now": NOW})
        self.assertEqual(proc.returncode, 1)
        self.assertIn(UNKNOWN, proc.stdout)

    def test_exit_2_naive_now(self):
        proc = self._run([], {"sensor_id": "power_meter_1", "calibration_ref": "ledger::cal-001",
                              "entries": [entry()], "now": "2026-12-13T18:00:00"})
        self.assertEqual(proc.returncode, 2)
        self.assertIn("error", proc.stdout)

    def test_main_self_check_function(self):
        self.assertEqual(main(["--self-check"]), 0)


if __name__ == "__main__":
    unittest.main()
