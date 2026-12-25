import unittest

from global_guard.agathon_assessment import assess_dimensions, DIMENSIONS


def record(before=None, after=None, **extra):
    return {
        "scope": "test-only",
        "baseline_ref": "baseline:test",
        "proposal_ref": "proposal:test",
        "before": before or {key: 50 for key in DIMENSIONS},
        "after": after or {key: 50 for key in DIMENSIONS},
        **extra,
    }


class AgathonAssessmentTests(unittest.TestCase):
    def test_equal_values_report_no_change(self):
        result = assess_dimensions(record())
        self.assertEqual(result["status"], "NO_CHANGE_DETECTED")
        self.assertEqual(result["execution_mode"], "ASSESSMENT_ONLY_NO_ACTION_AUTHORIZED_OR_EXECUTED")

    def test_benefit_improvement_is_candidate_not_proof(self):
        after = {key: 50 for key in DIMENSIONS}
        after["N"] = 60
        result = assess_dimensions(record(after=after))
        self.assertEqual(result["status"], "BALANCE_CANDIDATE_NO_DEGRADATION_DETECTED")
        self.assertEqual(result["evidence_status"], "DECLARED_INPUTS_NOT_INDEPENDENTLY_VERIFIED")

    def test_life_regression_is_hard_block(self):
        after = {key: 50 for key in DIMENSIONS}
        after["L"] = 49
        self.assertEqual(assess_dimensions(record(after=after))["status"], "HARD_BLOCK_REVIEW_REQUIRED")

    def test_basic_provision_regression_is_hard_block(self):
        after = {key: 50 for key in DIMENSIONS}
        after["W"] = 49
        self.assertEqual(assess_dimensions(record(after=after))["status"], "HARD_BLOCK_REVIEW_REQUIRED")

    def test_cost_dimension_increase_requires_review(self):
        after = {key: 50 for key in DIMENSIONS}
        after["S"] = 51
        self.assertEqual(assess_dimensions(record(after=after))["status"], "REVIEW_REQUIRED")

    def test_benefit_dimension_decrease_requires_review(self):
        after = {key: 50 for key in DIMENSIONS}
        after["N"] = 49
        self.assertEqual(assess_dimensions(record(after=after))["status"], "REVIEW_REQUIRED")

    def test_missing_dimension_is_unknown(self):
        after = {key: 50 for key in DIMENSIONS if key != "K"}
        self.assertEqual(assess_dimensions(record(after=after))["status"], "UNKNOWN")

    def test_bool_is_not_numeric_measurement(self):
        after = {key: 50 for key in DIMENSIONS}
        after["L"] = True
        self.assertEqual(assess_dimensions(record(after=after))["status"], "UNKNOWN")

    def test_missing_scope_is_unknown(self):
        item = record()
        item["scope"] = ""
        self.assertEqual(assess_dimensions(item)["status"], "UNKNOWN")

    def test_missing_baseline_reference_is_unknown(self):
        item = record()
        item["baseline_ref"] = ""
        self.assertEqual(assess_dimensions(item)["status"], "UNKNOWN")

    def test_missing_proposal_reference_is_unknown(self):
        item = record()
        item["proposal_ref"] = ""
        self.assertEqual(assess_dimensions(item)["status"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
