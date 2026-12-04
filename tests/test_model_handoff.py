"""Tests for the portable manual/model handoff adapter."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from controller.evidence_report import verify_report
from scripts.v91_model_handoff import HandoffError, build_handoff_report, validate_contribution


def sample():
    return {
        "schema_version": 1,
        "producer": "offline-model-example",
        "subject": "V91 contribution",
        "environment": "OFFLINE",
        "tools": ["plain text", "Python 3"],
        "findings": [
            {"claim": "A possible improvement was identified", "status": "VORSCHLAG"},
            {"claim": "Runtime deployment state", "status": "UNKNOWN"},
        ],
        "risks": ["The model has not inspected the live host"],
        "suggested_improvement": "Review the proposal in an isolated branch",
        "tests": ["Not run"],
        "required_authorization": "Repository owner approval for merge",
        "rollback": "Close the PR or revert the commit",
        "not_verified": ["No API", network, or multi-node execution"],
    }


class ManualHandoffTests(unittest.TestCase):
    def test_offline_manual_contribution_builds_canonical_report(self):
        report = build_handoff_report(sample())
        ok, reason = verify_report(report)
        self.assertTrue(ok, reason)
        self.assertEqual(report["producer"], "offline-model-example")
        self.assertEqual(len(report["items"]), 2)
        self.assertIn("OFFLINE", report["items"][0]["note"])

    def test_no_shared_grid_or_api_is_required(self):
        data = sample()
        data["tools"] = ["copy-paste text only"]
        self.assertEqual(validate_contribution(data)["environment"], "OFFLINE")

    def test_unknown_is_preserved_not_promoted(self):
        report = build_handoff_report(sample())
        self.assertEqual(report["items"][1]["status"], "UNKNOWN")

    def test_belegt_without_evidence_is_rejected(self):
        data = sample()
        data["findings"] = [{"claim": "unsubstantiated", "status": "BELEGT"}]
        with self.assertRaises(ValueError):
            build_handoff_report(data)

    def test_unknown_fields_are_rejected(self):
        data = sample()
        data["automatic_global_access"] = True
        with self.assertRaises(HandoffError):
            validate_contribution(data)

    def test_bad_environment_is_rejected(self):
        data = sample()
        data["environment"] = "MAGIC_GRID_REQUIRED"
        with self.assertRaises(HandoffError):
            validate_contribution(data)

    def test_report_roundtrip(self):
        report = build_handoff_report(sample())
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "handoff-report.json"
            path.write_text(json.dumps(report), encoding="utf-8")
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(verify_report(loaded)[0])


if __name__ == "__main__":
    unittest.main()
