#!/usr/bin/env python3
"""Pinning-Tests fuer docs/V91-BETRIEB-UND-TESTVERMERK-2027-01-01.md.

Prueft: Vermerk existiert, ist ASCII-rein, enthaelt Kernabschnitte; der
Audit-Pfad vetoet weiterhin actuator-Felder (Schutz gegen PR #858).
SYNTHETIC_TEST_DATA only; self-contained; pytest-kompatibel + unittest.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "controller"))

from measurement_audit_path import (  # noqa: E402
    ACTUATOR_FIELD_PRESENT,
    DECISION_VETO,
    FORBIDDEN_FIELDS,
    build_audit_record,
    verify_audit_record,
)
from measurement_ingest import RawMeasurement, SensorSpec  # noqa: E402

DOC = REPO / "docs" / "V91-BETRIEB-UND-TESTVERMERK-2027-01-01.md"
NOW = "2027-01-01T15:00:00+00:00"


def _build():
    return build_audit_record(
        measurement=RawMeasurement(
            sensor_id="s1", metric="load", value=1.5, unit="kW",
            timestamp=NOW, source="direct_sensor", calibration_ref="ledger::cal-1",
        ),
        specs={"load": SensorSpec(metric="load", unit="kW", minimum=0.0, maximum=100.0)},
        registry_entries=[{
            "sensor_id": "s1",
            "evidence": {"kind": "ledger_id", "value": "cal-1"},
            "calibrated_at": "2026-11-01T00:00:00+00:00",
        }],
        now=NOW,
        record_id="rec-001",
        adapter_id="ro-adapter-01",
        origin_mode="LOCAL_CALIBRATED",
        prev_hash="a" * 64,
        verified_by_independent_check=True,
    )


class VermerkTests(unittest.TestCase):
    def test_doc_exists_ascii_and_sections(self):
        self.assertTrue(DOC.is_file(), "Vermerk fehlt")
        raw = DOC.read_bytes()
        text = raw.decode("ascii")  # ASCII-pure, wirft sonst
        for marker in [
            "Testlage",
            "CI auf main",
            "Lokaler Lauf",
            "Robotik-Bausteine",
            "PR #858",
            "app.physicar",
            "Ehrliche Grenzen",
            "UNKNOWN",
            "f007ac88e329b32013a90c944bc5271eaeefea29",
        ]:
            self.assertIn(marker, text, "Marker fehlt: %s" % marker)

    def test_audit_path_still_vetoes_actuator_fields(self):
        self.assertIn("actuator_command", FORBIDDEN_FIELDS)
        rec = _build()
        injected = json.loads(json.dumps(rec))
        injected["actuator_command"] = {"relais": 1}
        check = verify_audit_record(injected)
        self.assertEqual(check["decision"], DECISION_VETO)
        self.assertIn(ACTUATOR_FIELD_PRESENT, check["error_codes"])

    def test_audit_module_builds_no_command_path(self):
        src = (REPO / "controller" / "measurement_audit_path.py").read_text(encoding="utf-8")
        self.assertIn("ACTUATOR_FIELD_PRESENT", src)
        self.assertNotIn("def send_command", src)
        self.assertNotIn("def drive", src)
        self.assertNotIn("def steer", src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
