"""Tests for the read-only storage assessment command in the V91 CLI."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "controller"))

from v91_cli import main  # noqa: E402
from v91_storage_assessment.storage import StorageCandidate, export_csv  # noqa: E402


def unknown_candidate():
    return StorageCandidate(
        candidate_id="UNKNOWN-STORE",
        storage_type="UNSPECIFIED",
        existing_or_previously_disturbed_site=False,
        lifetime_years=10.0,
        annual_delivered_kwh=100.0,
        degradation_per_year=0.01,
        technical_status="NICHT_GEPRUEFT",
        technical_evidence=None,
        eco_status="NICHT_GEPRUEFT",
    )


class StorageAssessmentCliTests(unittest.TestCase):
    def test_command_reports_unknown_candidate_without_promoting_it(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "candidates.csv"
            source.write_text(export_csv([unknown_candidate()]), encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["storage-assess", "--csv", str(source)])

        report = json.loads(output.getvalue())
        self.assertEqual(code, 0)
        self.assertEqual(report["candidate_count"], 1)
        self.assertEqual(report["execution"], "READ_ONLY")
        group = report["assessment"]["groups"]["NICHT_BEWERTBAR"]
        self.assertEqual(len(group), 1)
        self.assertEqual(group[0]["candidate_id"], "UNKNOWN-STORE")

    def test_invalid_csv_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "invalid.csv"
            source.write_text("wrong,header\n", encoding="utf-8")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = main(["storage-assess", "--csv", str(source)])

        self.assertEqual(code, 1)
        self.assertIn("error:", errors.getvalue())

    def test_header_only_csv_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "empty.csv"
            source.write_text(
                export_csv([]), encoding="utf-8"
            )
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = main(["storage-assess", "--csv", str(source)])

        self.assertEqual(code, 1)
        self.assertIn("no storage candidates", errors.getvalue())

    def test_invalid_encoding_fails_closed_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "broken-encoding.csv"
            source.write_bytes(b"\xff\xfe\x00\x00")
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = main(["storage-assess", "--csv", str(source)])

        self.assertEqual(code, 1)
        self.assertIn("error:", errors.getvalue())

    def test_missing_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "missing.csv"
            errors = io.StringIO()
            with contextlib.redirect_stderr(errors):
                code = main(["storage-assess", "--csv", str(source)])

        self.assertEqual(code, 1)
        self.assertIn("error:", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
