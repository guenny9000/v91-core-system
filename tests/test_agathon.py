import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "v91_agathon", ROOT / "global_guard" / "agathon.py"
)
AGATHON = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AGATHON)


def load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BALANCED = {
    "sicherheit": 0.7,
    "freiheit": 0.7,
    "nachhaltigkeit": 0.7,
    "wahrheit": 0.7,
    "wohlbefinden": 0.7,
    "resilienz": 0.7,
    "ressourcenverbrauch": 0.4,
}


class AgathonBalanceTests(unittest.TestCase):
    def test_balanced_vector_has_no_aggregate_score(self):
        result = AGATHON.balance(BALANCED)
        self.assertTrue(result["valid"])
        self.assertEqual(result["posture"], "AUSGLEICH")
        self.assertFalse(result["superformula"])
        self.assertIsNone(result["aggregate_score"])
        self.assertFalse(result["tools_executed"])
        self.assertEqual(result["findings"], [])

    def test_missing_dimension_stays_unknown(self):
        partial = dict(BALANCED)
        del partial["freiheit"]
        result = AGATHON.balance(partial)
        self.assertEqual(result["posture"], "UNVOLLSTAENDIG")
        self.assertEqual(result["dimensions"]["freiheit"]["status"], "UNKNOWN")
        self.assertIsNone(result["dimensions"]["freiheit"]["value"])

    def test_security_without_freedom_needs_balance(self):
        tilted = dict(BALANCED)
        tilted["sicherheit"] = 0.99
        tilted["freiheit"] = 0.2
        result = AGATHON.balance(tilted)
        self.assertEqual(result["posture"], "AUSGLEICH_NOETIG")
        codes = [item["code"] for item in result["findings"]]
        self.assertIn("SICHERHEIT_DRUECKT_FREIHEIT", codes)
        self.assertIn("EINSEITIGE_MAXIMIERUNG", codes)

    def test_extreme_efficiency_without_resilience_is_a_tension(self):
        tilted = dict(BALANCED)
        tilted["ressourcenverbrauch"] = 0.05
        tilted["resilienz"] = 0.2
        result = AGATHON.balance(tilted)
        codes = [item["code"] for item in result["findings"]]
        self.assertIn("EFFIZIENZ_DRUECKT_RESILIENZ", codes)

    def test_non_finite_score_is_rejected(self):
        tilted = dict(BALANCED)
        tilted["wahrheit"] = float("nan")
        result = AGATHON.balance(tilted)
        self.assertFalse(result["valid"])
        self.assertEqual(result["code"], "INVALID_SCORE")

    def test_people_are_not_demons_or_angels(self):
        for role in ("daemon", "engel"):
            with self.subTest(role=role):
                result = AGATHON.assess_statement({
                    "subject_kind": "mensch",
                    "classification": role,
                })
                self.assertFalse(result["allowed"])
                self.assertEqual(result["code"], "MENSCH_BLEIBT_MENSCH")

    def test_deliberate_suffering_is_the_hard_stop(self):
        result = AGATHON.assess_statement({
            "subject_kind": "prozess",
            "increases_suffering": True,
            "protects_life": True,
        })
        self.assertFalse(result["allowed"])
        self.assertEqual(result["code"], "LEID_VORSATZ")

    def test_full_good_claim_is_documented_not_verified(self):
        result = AGATHON.assess_statement({
            "subject_kind": "prozess",
            "protects_life": True,
            "reduces_suffering": True,
            "promotes_truth": True,
            "preserves_freedom": True,
            "enables_cooperation": True,
            "primary_aim": "kooperation",
        })
        self.assertTrue(result["allowed"])
        self.assertEqual(result["value_claim"], "POSITIVER_WERT_BEANSPRUCHT")
        self.assertEqual(result["evidence_status"], "DOCUMENTED")
        self.assertNotEqual(result["evidence_status"], "VERIFIED")
        self.assertFalse(result["claim_is_evidence"])

    def test_dominance_and_omniscience_are_findings_not_a_score(self):
        result = AGATHON.assess_statement({
            "subject_kind": "system",
            "primary_aim": "dominanz",
            "claims_complete_knowledge": True,
            "error_understood_before_removal": False,
        })
        self.assertTrue(result["allowed"])
        self.assertEqual(len(result["findings"]), 3)

    def test_containment_heals_patterns_and_refuses_destruction(self):
        record = {"subject_kind": "muster", "state": None, "reintegration_possible": True}
        for action, expected in (
            ("erkennen", "ERKANNT"),
            ("isolieren", "ISOLIERT"),
            ("ueberwachen", "UEBERWACHT"),
            ("dokumentieren", "DOKUMENTIERT"),
            ("korrigieren", "KORRIGIERT"),
            ("reintegrieren", "REINTEGRIERT"),
        ):
            step = AGATHON.transition(record, action)
            self.assertTrue(step["allowed"], action)
            self.assertEqual(step["state"], expected)
            self.assertFalse(step["destruction"])
            record = {**record, "state": step["state"]}
        denied = AGATHON.transition(record, "vernichten")
        self.assertFalse(denied["allowed"])
        self.assertEqual(denied["code"], "VERNICHTUNG_ABGELEHNT")

    def test_reintegration_stays_closed_when_recovery_is_impossible(self):
        record = {
            "subject_kind": "prozess",
            "state": "KORRIGIERT",
            "reintegration_possible": False,
        }
        step = AGATHON.transition(record, "reintegrieren")
        self.assertFalse(step["allowed"])
        self.assertEqual(step["code"], "REINTEGRATION_NICHT_MOEGLICH")
        self.assertEqual(step["state"], "KORRIGIERT")

    def test_durable_isolation_is_available_from_isolated(self):
        step = AGATHON.transition(
            {"subject_kind": "muster", "state": "ISOLIERT"},
            "dauerhaft_isolieren",
        )
        self.assertTrue(step["allowed"])
        self.assertEqual(step["state"], "DAUERHAFT_ISOLIERT")

    def test_quarantine_does_not_purge_or_loop(self):
        registry = ROOT / "control" / "orbit_registry.json"
        before = registry.read_bytes()
        orbit = load("v91_orbit_quarantine", "control/v91_clean_orbit_sync.py")
        result = orbit.V91SynchronousOrbitManager().execute_synchronized_cleanse()
        self.assertEqual(registry.read_bytes(), before)
        self.assertEqual(result["status"], "ISOLIERT")
        self.assertFalse(result["files_written"])
        self.assertEqual(result["objects_purged"], 0)

        daemon = load("v91_daemon_quarantine", "control/v91_ultimate_master_daemon.py")
        with self.assertRaises(SystemExit) as ctx:
            daemon.main_loop()
        self.assertEqual(ctx.exception.code, 2)

        guardian = load("v91_guardian_quarantine", "control/v91_master_guardian.py")
        with self.assertRaises(SystemExit) as ctx:
            guardian.main_loop()
        self.assertEqual(ctx.exception.code, 2)

        cleanup = load("v91_cleanup_quarantine", "control/v91_terrestrial_maritime_cleanup.py")
        logged = cleanup.log_event()
        self.assertEqual(logged["status"], "ISOLIERT")
        self.assertFalse(logged["files_written"])


if __name__ == "__main__":
    unittest.main()
