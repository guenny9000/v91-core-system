import unittest

from controller.protective_intervention import assess_event, validate_event


def event(**overrides):
    value = {
        "event_id": "test-001",
        "category": "system_integrity",
        "summary": "Synthetic test event",
        "observed_at": "2026-12-16T12:00:00+01:00",
        "evidence_refs": ["test://fixture/1"],
        "immediacy": "elevated",
    }
    value.update(overrides)
    return value


class ProtectiveInterventionTests(unittest.TestCase):
    def test_valid_event(self):
        self.assertEqual(validate_event(event()), [])

    def test_missing_evidence_is_not_proof(self):
        result = assess_event(event(category="deception", evidence_refs=[]))
        self.assertEqual(result["weltenwolf"], "UNVERIFIED_OR_CONTESTED_CLAIM")
        self.assertEqual(result["kettenbrecher"], "HOLD_FOR_HUMAN_DECISION")

    def test_moral_concern_never_triggers_enforcement(self):
        result = assess_event(event(category="ethical_concern", immediacy="immediate"))
        self.assertEqual(result["kettenbrecher"], "NO_ENFORCEMENT")
        self.assertEqual(result["recommended_action"], "ETHICAL_REFLECTION_OR_VOLUNTARY_REVIEW")

    def test_real_immediate_safety_risk_overrides_moral_label(self):
        result = assess_event(event(
            category="ethical_concern", immediacy="immediate", human_safety_risk=True
        ))
        self.assertEqual(result["kettenbrecher"], "EMERGENCY_ESCALATION")

    def test_immediate_human_safety_risk_escalates_only(self):
        result = assess_event(event(
            category="violence", immediacy="immediate", human_safety_risk=True
        ))
        self.assertEqual(result["kettenbrecher"], "EMERGENCY_ESCALATION")
        self.assertIn("does not contact", result["note"])

    def test_owned_reversible_authorized_noncritical_automation_can_be_paused_by_caller(self):
        result = assess_event(event(
            owned_system_hazard=True,
            target_is_owned=True,
            operator_authorized=True,
            reversible_pause_available=True,
            life_critical_service=False,
        ))
        self.assertEqual(
            result["recommended_action"],
            "PAUSE_ONLY_THE_AUTHORIZED_OWNED_AUTOMATION",
        )
        self.assertTrue(result["requires_human_review"])

    def test_no_pause_when_life_criticality_is_unknown(self):
        result = assess_event(event(
            owned_system_hazard=True,
            target_is_owned=True,
            operator_authorized=True,
            reversible_pause_available=True,
        ))
        self.assertNotEqual(result["recommended_action"], "PAUSE_ONLY_THE_AUTHORIZED_OWNED_AUTOMATION")

    def test_no_pause_for_life_critical_service(self):
        result = assess_event(event(
            owned_system_hazard=True,
            target_is_owned=True,
            operator_authorized=True,
            reversible_pause_available=True,
            life_critical_service=True,
        ))
        self.assertNotEqual(result["recommended_action"], "PAUSE_ONLY_THE_AUTHORIZED_OWNED_AUTOMATION")

    def test_no_pause_without_all_authorization_conditions(self):
        result = assess_event(event(
            owned_system_hazard=True,
            target_is_owned=True,
            operator_authorized=False,
            reversible_pause_available=True,
        ))
        self.assertNotEqual(
            result["recommended_action"],
            "PAUSE_ONLY_THE_AUTHORIZED_OWNED_AUTOMATION",
        )

    def test_naive_timestamp_rejected(self):
        self.assertTrue(validate_event(event(observed_at="2026-12-16T12:00:00")))

    def test_unknown_field_rejected(self):
        self.assertTrue(validate_event(event(secret_override=True)))

    def test_unhashable_category_is_rejected_without_crashing(self):
        self.assertTrue(validate_event(event(category=["deception"])))

    def test_unhashable_immediacy_is_rejected_without_crashing(self):
        self.assertTrue(validate_event(event(immediacy=["immediate"])))

    def test_bad_confidence_rejected(self):
        self.assertTrue(validate_event(event(confidence=1.5)))

    def test_malformed_root_is_safe(self):
        result = assess_event(None)  # type: ignore[arg-type]
        self.assertFalse(result["valid"])
        self.assertEqual(result["kettenbrecher"], "NO_ACTION")


if __name__ == "__main__":
    unittest.main()
