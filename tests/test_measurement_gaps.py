from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "controller"))

from measurement_gaps import (  # noqa: E402
    GapStatus,
    MeasurementEvidence,
    MetricRequirement,
    assess_measurement_gaps,
)

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)
REQUIREMENT = MetricRequirement("temperature", "degC", 300)


def evidence(**overrides: str) -> MeasurementEvidence:
    values = {
        "metric_id": "temperature",
        "unit": "degC",
        "observed_at": "2027-01-01T11:58:00Z",
        "quality_state": "VALID",
        "source_type": "DIRECT_SENSOR",
        "source_id": "sensor-1",
    }
    values.update(overrides)
    return MeasurementEvidence(**values)


class MeasurementGapTests(unittest.TestCase):
    def test_current_valid_evidence_covers_requirement(self) -> None:
        result = assess_measurement_gaps([REQUIREMENT], [evidence()], now=NOW)
        self.assertEqual(result[0].status, GapStatus.COVERED)

    def test_missing_evidence_stays_missing(self) -> None:
        result = assess_measurement_gaps([REQUIREMENT], [], now=NOW)
        self.assertEqual(result[0].status, GapStatus.MISSING)

    def test_stale_evidence_is_not_coverage(self) -> None:
        old = evidence(observed_at="2027-01-01T11:00:00Z")
        result = assess_measurement_gaps([REQUIREMENT], [old], now=NOW)
        self.assertEqual(result[0].status, GapStatus.STALE)

    def test_unit_mismatch_is_not_converted(self) -> None:
        result = assess_measurement_gaps(
            [REQUIREMENT], [evidence(unit="degF")], now=NOW
        )
        self.assertEqual(result[0].status, GapStatus.UNIT_MISMATCH)

    def test_quarantined_evidence_is_not_coverage(self) -> None:
        result = assess_measurement_gaps(
            [REQUIREMENT], [evidence(quality_state="QUARANTINE")], now=NOW
        )
        self.assertEqual(result[0].status, GapStatus.QUARANTINE)

    def test_synthetic_evidence_is_never_live_coverage(self) -> None:
        result = assess_measurement_gaps(
            [REQUIREMENT], [evidence(source_type="SYNTHETIC")], now=NOW
        )
        self.assertEqual(result[0].status, GapStatus.QUARANTINE)

    def test_duplicate_evidence_is_conflict(self) -> None:
        result = assess_measurement_gaps(
            [REQUIREMENT], [evidence(), evidence(source_id="sensor-2")], now=NOW
        )
        self.assertEqual(result[0].status, GapStatus.CONFLICT)

    def test_naive_timestamp_is_unverifiable(self) -> None:
        result = assess_measurement_gaps(
            [REQUIREMENT], [evidence(observed_at="2027-01-01T11:58:00")], now=NOW
        )
        self.assertEqual(result[0].status, GapStatus.UNVERIFIABLE)

    def test_future_timestamp_is_unverifiable(self) -> None:
        result = assess_measurement_gaps(
            [REQUIREMENT], [evidence(observed_at="2027-01-01T12:01:00Z")], now=NOW
        )
        self.assertEqual(result[0].status, GapStatus.UNVERIFIABLE)

    def test_duplicate_requirements_are_rejected(self) -> None:
        with self.assertRaises(ValueError):
            assess_measurement_gaps([REQUIREMENT, REQUIREMENT], [], now=NOW)

    def test_naive_current_time_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            assess_measurement_gaps(
                [REQUIREMENT], [], now=datetime(2027, 1, 1, 12, 0)
            )

    def test_invalid_freshness_limit_is_rejected(self) -> None:
        for value in (0, -1, float("inf"), True, 10**10000):
            with self.subTest(value=value), self.assertRaises(ValueError):
                MetricRequirement("temperature", "degC", value)

    def test_unknown_source_type_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            evidence(source_type="UNTRUSTED_GUESS")


if __name__ == "__main__":
    unittest.main()
