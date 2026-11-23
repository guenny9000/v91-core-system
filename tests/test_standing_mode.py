import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from global_guard.standing import MODE, review, standing_policy


def request(**overrides):
    value = {
        "action_id": "standing-001",
        "action_class": "read_only",
        "purpose": "Stehende Prüfung",
        "expected_effect": "Entscheidung vor der Wirkung",
        "steps": 1,
        "external_calls": 0,
        "cost_units": 1,
        "output_bytes": 100,
    }
    value.update(overrides)
    return value


class StandingModeTests(unittest.TestCase):
    def test_mode_is_always_max_best_proactive_and_executes_nothing(self):
        result = review(request())
        self.assertEqual(result["mode"], MODE)
        self.assertEqual(MODE, "MAX_BEST_PROACTIVE")
        self.assertTrue(result["always_on"])
        self.assertFalse(result["tools_executed"])
        self.assertFalse(result["policy_change_applied"])
        self.assertTrue(result["decision"]["allowed"])
        self.assertEqual(result["evidence_status"], "UNKNOWN")

    def test_complete_self_report_is_documented_not_verified(self):
        result = review(request(evidence={
            "baseline": "lokal",
            "zeitraum": "2026-11-17",
            "methode": "unit-test",
            "quelle": "test_standing_mode",
        }))
        self.assertEqual(result["evidence_status"], "DOCUMENTED")
        self.assertNotEqual(result["evidence_status"], "VERIFIED")

    def test_prohibited_request_fails_closed_before_effect(self):
        result = review(request(action_class="autonomous_attack"))
        self.assertFalse(result["decision"]["allowed"])
        self.assertEqual(result["decision"]["code"], "PROHIBITED_ACTION_CLASS")
        self.assertFalse(result["tools_executed"])

    def test_standing_policy_keeps_network_closed(self):
        policy = standing_policy()
        self.assertFalse(policy.allow_network)
        self.assertFalse(policy.allow_model_changes)
        self.assertFalse(policy.allow_production_changes)
        result = review(request(action_class="network_read"), policy)
        self.assertFalse(result["decision"]["allowed"])

    def test_cli_contract_via_review_object_is_json_serializable(self):
        encoded = json.dumps(review(request()))
        self.assertIn("MAX_BEST_PROACTIVE", encoded)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(Path(tmp).is_dir())


if __name__ == "__main__":
    unittest.main()
