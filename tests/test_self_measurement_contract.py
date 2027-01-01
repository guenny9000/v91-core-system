#!/usr/bin/env python3
"""Pinning tests for the self-measurement contract and its real code.

All measurement inputs are SYNTHETIC_TEST_DATA. The tests pin documentation
to the existing read-only registry; they do not claim sensors, production,
independent operational verification, or real-world impact.
"""
from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "controller"))

from measurement_gaps import (  # noqa: E402
    ALLOWED_SOURCE_TYPES,
    GapStatus,
    MeasurementEvidence,
    MetricRequirement,
    assess_measurement_gaps,
)

CAPABILITY_DOC = REPO / "docs" / "V91-CAPABILITY-AWARE-MODEL-AUTONOMY.md"
LEARNING_DOC = REPO / "docs" / "V91-LERNBLOCK-GEMEINWOHLDIENST.md"
ARCHIVE = REPO / "docs" / "archive" / "V91-ARCHITEKTUR-AENDERUNGSLOG.md"
NOW = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)


def _evidence(**overrides: str) -> MeasurementEvidence:
    values = {
        "metric_id": "temperature",
        "unit": "degC",
        "observed_at": "2027-01-01T11:58:00Z",
        "quality_state": "VALID",
        "source_type": "DIRECT_SENSOR",
        "source_id": "synthetic-sensor-1",
    }
    values.update(overrides)
    return MeasurementEvidence(**values)


class SelfMeasurementContractTests(unittest.TestCase):
    def test_capability_doc_names_real_bounded_implementations(self) -> None:
        text = CAPABILITY_DOC.read_text(encoding="utf-8")
        for marker in (
            "Self-measurement and modular self-extension",
            "controller/measurement_gaps.py",
            "controller/calibration_ingest_gate.py",
            "controller/measurement_audit_path.py",
            "explicit authorization",
            "Synthetic data is never live evidence",
            "No automatic self-promotion to production",
            "Real local sensor adapters",
        ):
            self.assertIn(marker, text)

    def test_learning_doc_preserves_safety_and_stages(self) -> None:
        text = LEARNING_DOC.read_text(encoding="utf-8")
        for marker in (
            "STATUS: DOCUMENTED_PROPOSAL | IMPLEMENTATION: NOT YET VERIFIED",
            "Keine Selbstfreigabe",
            "SYNTHETIC ist niemals REAL-Messung",
            "D. ADAPTER",
            "echten lokalen Daten",
            "G. RELEASE",
            "Weltweiter Dauerbetrieb ist NICHT_NACHGEWIESEN",
        ):
            self.assertIn(marker, text)

    def test_source_vocabulary_matches_real_registry(self) -> None:
        required = {
            "DIRECT_SENSOR",
            "DIRECT_SYSTEM_API",
            "EXTERNAL_DATA",
            "CALCULATED",
            "ESTIMATED",
            "MANUAL_ENTRY",
            "SYNTHETIC",
        }
        capability = CAPABILITY_DOC.read_text(encoding="utf-8")
        learning = LEARNING_DOC.read_text(encoding="utf-8")
        for source_type in required:
            self.assertIn(source_type, capability)
            self.assertIn(source_type, learning)
        self.assertTrue(required.issubset(ALLOWED_SOURCE_TYPES))

    def test_real_registry_distinguishes_covered_missing_and_synthetic(self) -> None:
        requirement = MetricRequirement("temperature", "degC", 300)
        covered = assess_measurement_gaps(
            [requirement], [_evidence()], now=NOW
        )[0]
        missing = assess_measurement_gaps([requirement], [], now=NOW)[0]
        synthetic = assess_measurement_gaps(
            [requirement], [_evidence(source_type="SYNTHETIC")], now=NOW
        )[0]
        self.assertEqual(covered.status, GapStatus.COVERED)
        self.assertEqual(missing.status, GapStatus.MISSING)
        self.assertEqual(synthetic.status, GapStatus.QUARANTINE)

    def test_real_registry_does_not_convert_or_refresh_stale_values(self) -> None:
        requirement = MetricRequirement("temperature", "degC", 300)
        mismatch = assess_measurement_gaps(
            [requirement], [_evidence(unit="degF")], now=NOW
        )[0]
        stale = assess_measurement_gaps(
            [requirement],
            [_evidence(observed_at="2027-01-01T11:00:00Z")],
            now=NOW,
        )[0]
        self.assertEqual(mismatch.status, GapStatus.UNIT_MISMATCH)
        self.assertEqual(stale.status, GapStatus.STALE)

    def test_archive_line_is_unique_and_mark_consistent(self) -> None:
        lines = [
            line
            for line in ARCHIVE.read_text(encoding="utf-8").splitlines()
            if line.startswith("- 2027-01-01 PR #918 [VIBE-")
        ]
        self.assertEqual(len(lines), 1)
        line = lines[0]
        self.assertEqual(line.count("[VIBE-"), 2)
        start = line.split("[VIBE-", 1)[1].split("]", 1)[0]
        end = line.rsplit("[VIBE-", 1)[1].split("]", 1)[0]
        self.assertEqual(start, end)
        self.assertIn("tests/test_self_measurement_contract.py", line)


if __name__ == "__main__":
    unittest.main(verbosity=2)
