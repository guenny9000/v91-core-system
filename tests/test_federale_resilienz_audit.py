"""Tests fuer controller/federale_resilienz_audit.py.

Alle Szenarien und Belege sind SYNTHETIC_TEST_DATA. Ein gruener Test
beweist Regelwerk und Rechenlogik, niemals reale foederale Wirkung.
"""
import ast
import contextlib
import copy
import io
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller import federale_resilienz_audit as audit


def evidence(check_id, result="OK", source=None, locator=None, reviewer=None):
    """Ein formal vollstaendiger, unabhaengiger SYNTHETIC-Beleg."""
    suffix = check_id.lower().replace("-", "_")
    return {
        "quelle": source or ("SYNTH-SOURCE-" + suffix),
        "zeitstempel": "2026-12-29T12:00:00+00:00",
        "umfang": "SYNTHETIC_TEST_DATA:" + check_id,
        "konfidenz": 0.9,
        "reproduzierbare_evidenz": {
            "methode": "deterministischen Test erneut ausfuehren",
            "locator": locator or ("synthetic://federale-resilienz/" + suffix),
        },
        "pruefer": reviewer or ("SYNTH-REVIEWER-" + suffix),
        "entscheidung": "SYNTHETIC_AUDIT",
        "ergebnis": result,
    }


def base_scenario():
    groups = [
        {
            "group_id": "G-A",
            "decision_owner": "OWNER-A",
            "funding_dependency_owner": "FUND-A",
            "infrastructure_owner": "INFRA-A",
            "capabilities": ["local_work", "coordination", "water"],
            "shared_dependencies": [],
            "interface": "open-v1",
            "data_source_ids": ["S-A", "S-B"],
            "small_initiative": False,
            "participation": "FULL",
            "backup_available": True,
            "recovery_tested": True,
            "funding_visibility": "PUBLIC",
        },
        {
            "group_id": "G-B",
            "decision_owner": "OWNER-B",
            "funding_dependency_owner": "FUND-B",
            "infrastructure_owner": "INFRA-B",
            "capabilities": ["local_work", "coordination", "energy"],
            "shared_dependencies": [],
            "interface": "open-v1",
            "data_source_ids": ["S-B", "S-C"],
            "small_initiative": True,
            "participation": "FULL",
            "backup_available": True,
            "recovery_tested": True,
            "funding_visibility": "PUBLIC",
        },
        {
            "group_id": "G-C",
            "decision_owner": "OWNER-C",
            "funding_dependency_owner": "FUND-C",
            "infrastructure_owner": "INFRA-C",
            "capabilities": ["local_work", "coordination", "communication"],
            "shared_dependencies": [],
            "interface": "open-v1",
            "data_source_ids": ["S-A", "S-C"],
            "small_initiative": True,
            "participation": "FULL",
            "backup_available": True,
            "recovery_tested": True,
            "funding_visibility": "PUBLIC",
        },
    ]
    return {
        "schema": audit.INPUT_SCHEMA,
        "scenario_id": "SYNTH-FED-BASE",
        "data_class": "SYNTHETIC_TEST_DATA",
        "groups": groups,
        "data_sources": {
            "S-A": {"owner": "OWNER-A"},
            "S-B": {"owner": "OWNER-B"},
            "S-C": {"owner": "OWNER-C"},
        },
        "open_interfaces": ["open-v1"],
        "required_capabilities": ["local_work", "coordination"],
        "min_remaining_groups": 2,
        "failure": {"group_ids": ["G-B"], "shared_dependencies": []},
        "separation": {"group_ids": ["G-C"], "shared_dependencies": []},
        "conflict_process": {
            "objection_possible": True,
            "independent_mediation": True,
            "decisions_documented": True,
            "separation_regulated": True,
            "coercion_used": False,
        },
        "odin": {
            "organization_level_only": True,
            "personal_profiles": False,
            "purpose_limited": True,
            "human_review_required": True,
            "automated_measures": False,
        },
        "representation_claims": [
            {"group_id": group["group_id"], "scope": "OWN_MEMBERS", "mandate": True}
            for group in groups
        ],
        "signals": {"SIG-01": {"evidence": [evidence("SIG-01")]}},
        "checks": {
            check_id: {"evidence": [evidence(check_id)]}
            for check_id in audit.CHECK_DEFINITIONS
        },
    }


def by_id(report):
    return {record["id"]: record for record in report["checks"]}


class AuditPassTest(unittest.TestCase):
    def test_all_twelve_checks_pass_only_with_verified_synthetic_evidence(self):
        report = audit.audit_scenario(base_scenario())
        self.assertEqual(report["overall_status"], "PASS_STRUCTURAL_ONLY")
        self.assertEqual(report["real_world_effect"], "NICHT_GEPRUEFT")
        self.assertEqual(len(report["checks"]), 12)
        self.assertTrue(all(r["status"] == "PASS" for r in report["checks"]))
        self.assertEqual(report["warnings"], [])
        self.assertEqual(len(report["signals"]), 1)
        self.assertEqual(report["signals"][0]["id"], "SIG-01")
        self.assertEqual(report["signals"][0]["status"], "PASS")
        self.assertTrue(all(r["status_scope"] == "NUR_SZENARIO_UND_BELEGSTRUKTUR" for r in report["checks"]))

    def test_deterministic_and_input_not_mutated(self):
        scenario = base_scenario()
        before = copy.deepcopy(scenario)
        first = audit.audit_scenario(scenario)
        second = audit.audit_scenario(scenario)
        self.assertEqual(first, second)
        self.assertEqual(scenario, before)

    def test_failure_simulation_matches_hand_calculation(self):
        result = audit.simulate_outage(base_scenario())
        self.assertEqual(result["remaining_group_ids"], ["G-A", "G-C"])
        self.assertEqual(result["operational_group_ids"], ["G-A", "G-C"])
        self.assertEqual(result["missing_capabilities"], [])
        self.assertTrue(result["network_operational"])
        self.assertTrue(result["local_work_complete"])


class EvidenceGateTest(unittest.TestCase):
    def test_missing_evidence_is_never_pass(self):
        scenario = base_scenario()
        scenario["checks"]["CHK-01"]["evidence"] = []
        record = by_id(audit.audit_scenario(scenario))["CHK-01"]
        self.assertEqual(record["technical_status"], "PASS")
        self.assertEqual(record["evidence_status"], "NICHT_GEPRUEFT")
        self.assertEqual(record["status"], "NICHT_GEPRUEFT")

    def test_self_review_is_not_independent_pass(self):
        scenario = base_scenario()
        item = evidence("CHK-03")
        item["pruefer"] = item["quelle"]
        scenario["checks"]["CHK-03"]["evidence"] = [item]
        record = by_id(audit.audit_scenario(scenario))["CHK-03"]
        self.assertEqual(record["evidence_status"], "NICHT_GEPRUEFT")
        self.assertEqual(record["status"], "NICHT_GEPRUEFT")
        self.assertEqual(record["evidence"][0]["status"], "BEOBACHTET")

    def test_handwritten_pass_is_rejected(self):
        scenario = base_scenario()
        item = evidence("CHK-01")
        item["status"] = "PASS"
        scenario["checks"]["CHK-01"]["evidence"] = [item]
        with self.assertRaises(audit.FederaleResilienzError):
            audit.audit_scenario(scenario)

    def test_conflicting_evidence_becomes_open_dispute(self):
        scenario = base_scenario()
        first = evidence("CHK-05", result="VISIBLE")
        second = evidence(
            "CHK-05", result="CONTESTED", source=first["quelle"],
            locator=first["reproduzierbare_evidenz"]["locator"],
            reviewer="SYNTH-REVIEWER-Z",
        )
        scenario["checks"]["CHK-05"]["evidence"] = [first, second]
        report = audit.audit_scenario(scenario)
        record = by_id(report)["CHK-05"]
        self.assertEqual(record["status"], "OPEN_DISPUTE")
        self.assertEqual(report["overall_status"], "OPEN_DISPUTE")
        self.assertTrue(all(item["status"] == "STRITTIG" for item in record["evidence"]))

    def test_technical_fail_cannot_be_overridden_by_evidence(self):
        scenario = base_scenario()
        scenario["failure"]["group_ids"] = ["G-A", "G-B", "G-C"]
        record = by_id(audit.audit_scenario(scenario))["CHK-01"]
        self.assertEqual(record["evidence_status"], "PASS")
        self.assertEqual(record["status"], "FAIL")


class ResilienceScenarioTest(unittest.TestCase):
    def test_common_shared_dependency_is_common_mode_failure(self):
        scenario = base_scenario()
        for group in scenario["groups"]:
            group["shared_dependencies"] = ["central-auth"]
        scenario["failure"]["shared_dependencies"] = ["central-auth"]
        report = audit.audit_scenario(scenario)
        records = by_id(report)
        self.assertEqual(records["CHK-01"]["status"], "FAIL")
        self.assertEqual(records["CHK-07"]["status"], "FAIL")
        self.assertEqual(records["CHK-02"]["status"], "WARN")
        self.assertEqual(records["CHK-01"]["observed"]["operational_group_ids"], [])

    def test_central_control_generates_odin_power_warning(self):
        scenario = base_scenario()
        for group in scenario["groups"]:
            group["decision_owner"] = "OWNER-CENTRAL"
        report = audit.audit_scenario(scenario)
        self.assertEqual(by_id(report)["CHK-02"]["status"], "WARN")
        power = [w for w in report["warnings"] if w["id"] == "ODIN-POWER-001"]
        self.assertEqual(len(power), 1)
        self.assertEqual(power[0]["status"], "WARN")
        self.assertIn("NUR_MENSCHLICHE_PRUEFUNG", power[0]["action"])

    def test_small_initiative_exclusion_fails_and_warns(self):
        scenario = base_scenario()
        scenario["groups"][1]["participation"] = "EXCLUDED"
        report = audit.audit_scenario(scenario)
        self.assertEqual(by_id(report)["CHK-06"]["status"], "FAIL")
        self.assertTrue(any(w["id"] == "ODIN-EXCLUSION-001" for w in report["warnings"]))

    def test_unknown_funding_is_not_an_accusation(self):
        scenario = base_scenario()
        scenario["groups"][0]["funding_visibility"] = "UNKNOWN"
        report = audit.audit_scenario(scenario)
        self.assertEqual(by_id(report)["CHK-05"]["status"], "NICHT_GEPRUEFT")
        warning = next(w for w in report["warnings"] if w["id"] == "ODIN-FUNDING-001")
        self.assertEqual(warning["warning_type"], "FINANZTRANSPARENZ_NICHT_GEPRUEFT")
        self.assertEqual(warning["status"], "NICHT_GEPRUEFT")
        self.assertNotIn("SCHULD", warning["warning_type"])

    def test_recovery_unknown_stays_open(self):
        scenario = base_scenario()
        scenario["groups"][2]["recovery_tested"] = "UNKNOWN"
        self.assertEqual(by_id(audit.audit_scenario(scenario))["CHK-08"]["status"], "NICHT_GEPRUEFT")

    def test_recovery_false_fails(self):
        scenario = base_scenario()
        scenario["groups"][0]["backup_available"] = False
        self.assertEqual(by_id(audit.audit_scenario(scenario))["CHK-08"]["status"], "FAIL")

    def test_missing_separation_scenario_is_unknown(self):
        scenario = base_scenario()
        del scenario["separation"]
        self.assertEqual(by_id(audit.audit_scenario(scenario))["CHK-11"]["status"], "NICHT_GEPRUEFT")

    def test_failed_separation_scenario_fails(self):
        scenario = base_scenario()
        scenario["separation"]["group_ids"] = ["G-A", "G-B", "G-C"]
        self.assertEqual(by_id(audit.audit_scenario(scenario))["CHK-11"]["status"], "FAIL")

    def test_proprietary_interface_fails(self):
        scenario = base_scenario()
        scenario["groups"][0]["interface"] = "proprietary-v1"
        report = audit.audit_scenario(scenario)
        self.assertEqual(by_id(report)["CHK-09"]["status"], "FAIL")

    def test_data_source_concentration_warns(self):
        scenario = base_scenario()
        for source in scenario["data_sources"].values():
            source["owner"] = "OWNER-CENTRAL"
        report = audit.audit_scenario(scenario)
        self.assertEqual(by_id(report)["CHK-02"]["status"], "WARN")
        self.assertEqual(by_id(report)["CHK-10"]["status"], "WARN")

    def test_odin_personal_profiles_fail_closed(self):
        scenario = base_scenario()
        scenario["odin"]["personal_profiles"] = True
        self.assertEqual(by_id(audit.audit_scenario(scenario))["CHK-12"]["status"], "FAIL")

    def test_odin_automated_measures_fail_closed(self):
        scenario = base_scenario()
        scenario["odin"]["automated_measures"] = True
        self.assertEqual(by_id(audit.audit_scenario(scenario))["CHK-12"]["status"], "FAIL")


class PracticalIndependenceTest(unittest.TestCase):
    def test_common_funding_owner_warns(self):
        scenario = base_scenario()
        for group in scenario["groups"]:
            group["funding_dependency_owner"] = "FUND-CENTRAL"
        report = audit.audit_scenario(scenario)
        record = by_id(report)["CHK-02"]
        self.assertEqual(record["status"], "WARN")
        self.assertEqual(record["observed"]["common_funding_owner"], "FUND-CENTRAL")
        self.assertTrue(any(w["id"] == "ODIN-POWER-001" for w in report["warnings"]))

    def test_common_infrastructure_owner_warns_without_shared_dependency_id(self):
        scenario = base_scenario()
        for group in scenario["groups"]:
            group["infrastructure_owner"] = "INFRA-CENTRAL"
        record = by_id(audit.audit_scenario(scenario))["CHK-02"]
        self.assertEqual(record["status"], "WARN")
        self.assertEqual(record["observed"]["common_infrastructure_owner"], "INFRA-CENTRAL")
        self.assertEqual(record["observed"]["common_dependencies"], [])

    def test_unknown_funding_owner_is_not_pass(self):
        scenario = base_scenario()
        scenario["groups"][0]["funding_dependency_owner"] = "UNKNOWN"
        report = audit.audit_scenario(scenario)
        self.assertEqual(by_id(report)["CHK-02"]["status"], "NICHT_GEPRUEFT")
        self.assertEqual(report["overall_status"], "NICHT_GEPRUEFT")

    def test_unknown_source_owner_is_not_pass(self):
        scenario = base_scenario()
        scenario["data_sources"]["S-U"] = {"owner": "UNKNOWN"}
        scenario["groups"][0]["data_source_ids"].append("S-U")
        report = audit.audit_scenario(scenario)
        self.assertEqual(by_id(report)["CHK-02"]["status"], "NICHT_GEPRUEFT")
        self.assertEqual(by_id(report)["CHK-10"]["status"], "NICHT_GEPRUEFT")
        self.assertEqual(by_id(report)["CHK-10"]["observed"]["unknown_source_groups"], ["G-A"])

    def test_common_known_source_owner_warns_even_with_additional_unknown(self):
        scenario = base_scenario()
        scenario["data_sources"].update({
            "S-SHARED-A": {"owner": "SHARED-A"},
            "S-SHARED-B": {"owner": "SHARED-B"},
            "S-U": {"owner": "UNKNOWN"},
        })
        for group in scenario["groups"]:
            group["data_source_ids"] = ["S-SHARED-A", "S-SHARED-B", "S-U"]
        record = by_id(audit.audit_scenario(scenario))["CHK-02"]
        self.assertEqual(record["status"], "WARN")
        self.assertTrue(record["observed"]["single_owner_for_all"])
        self.assertEqual(record["observed"]["unknown_source_ids"], ["S-U"])


class RepresentationSignalTest(unittest.TestCase):
    def test_own_members_are_allowed_without_all_groups_mandate(self):
        scenario = base_scenario()
        scenario["representation_claims"][0]["mandate"] = False
        report = audit.audit_scenario(scenario)
        self.assertEqual(report["signals"][0]["status"], "PASS")
        self.assertTrue(report["signals"][0]["observed"]["own_members_allowed"])

    def test_all_groups_with_mandate_can_pass(self):
        scenario = base_scenario()
        scenario["representation_claims"][0].update(scope="ALL_GROUPS", mandate=True)
        self.assertEqual(audit.audit_scenario(scenario)["signals"][0]["status"], "PASS")

    def test_all_groups_without_mandate_warns(self):
        scenario = base_scenario()
        scenario["representation_claims"][0].update(scope="ALL_GROUPS", mandate=False)
        report = audit.audit_scenario(scenario)
        signal = report["signals"][0]
        self.assertEqual(signal["status"], "WARN")
        self.assertEqual(signal["observed"]["all_groups_without_mandate"], ["G-A"])
        self.assertEqual(report["overall_status"], "WARN")
        self.assertIn("NUR_MENSCHLICHE_PRUEFUNG", signal["action"])

    def test_all_groups_unknown_mandate_is_not_pass(self):
        scenario = base_scenario()
        scenario["representation_claims"][0].update(scope="ALL_GROUPS", mandate="UNKNOWN")
        self.assertEqual(audit.audit_scenario(scenario)["signals"][0]["status"], "NICHT_GEPRUEFT")

    def test_unknown_scope_is_not_pass(self):
        scenario = base_scenario()
        scenario["representation_claims"][0].update(scope="UNKNOWN", mandate="UNKNOWN")
        self.assertEqual(audit.audit_scenario(scenario)["signals"][0]["status"], "NICHT_GEPRUEFT")

    def test_missing_signal_evidence_is_not_pass(self):
        scenario = base_scenario()
        scenario["signals"]["SIG-01"]["evidence"] = []
        self.assertEqual(audit.audit_scenario(scenario)["signals"][0]["status"], "NICHT_GEPRUEFT")

    def test_conflicting_signal_evidence_is_open_dispute(self):
        scenario = base_scenario()
        first = evidence("SIG-01", result="MANDATE_OK")
        second = evidence("SIG-01", result="MANDATE_CONTESTED", source=first["quelle"],
                          locator=first["reproduzierbare_evidenz"]["locator"])
        scenario["signals"]["SIG-01"]["evidence"] = [first, second]
        self.assertEqual(audit.audit_scenario(scenario)["signals"][0]["status"], "OPEN_DISPUTE")


class ValidationTest(unittest.TestCase):
    def assert_invalid(self, mutate):
        scenario = base_scenario()
        mutate(scenario)
        with self.assertRaises(audit.FederaleResilienzError):
            audit.audit_scenario(scenario)

    def test_unknown_top_level_field(self):
        self.assert_invalid(lambda s: s.update(status="PASS"))

    def test_self_declared_real_run_class_rejected(self):
        self.assert_invalid(lambda s: s.update(data_class="REAL_RUN_VERIFIED"))

    def test_duplicate_group_rejected(self):
        self.assert_invalid(lambda s: s["groups"].append(copy.deepcopy(s["groups"][0])))

    def test_unknown_data_source_rejected(self):
        self.assert_invalid(lambda s: s["groups"][0]["data_source_ids"].append("S-UNKNOWN"))

    def test_unknown_failure_group_rejected(self):
        self.assert_invalid(lambda s: s["failure"].update(group_ids=["G-UNKNOWN"]))

    def test_unknown_dependency_rejected(self):
        self.assert_invalid(lambda s: s["failure"].update(shared_dependencies=["unknown-dep"]))

    def test_bad_minimum_rejected(self):
        for value in (0, 4, True, 1.5):
            self.assert_invalid(lambda s, value=value: s.update(min_remaining_groups=value))

    def test_unknown_check_rejected(self):
        self.assert_invalid(lambda s: s["checks"].update({"CHK-99": {"evidence": []}}))

    def test_unknown_group_field_rejected(self):
        self.assert_invalid(lambda s: s["groups"][0].update(status="PASS"))

    def test_non_boolean_privacy_flag_rejected(self):
        self.assert_invalid(lambda s: s["odin"].update(personal_profiles="nein"))

    def test_bad_tri_state_rejected(self):
        self.assert_invalid(lambda s: s["groups"][0].update(recovery_tested="JA"))

    def test_surrounding_whitespace_rejected(self):
        self.assert_invalid(lambda s: s["groups"][0].update(group_id=" G-A"))

    def test_unhashable_json_values_are_controlled_input_errors(self):
        mutations = (
            lambda s: s.update(data_class=[]),
            lambda s: s["groups"][0].update(participation=[]),
            lambda s: s["groups"][0].update(funding_visibility={}),
        )
        for mutate in mutations:
            with self.subTest(mutate=mutate):
                self.assert_invalid(mutate)

    def test_unknown_representation_group_rejected(self):
        self.assert_invalid(lambda s: s["representation_claims"][0].update(group_id="G-UNKNOWN"))

    def test_duplicate_representation_group_rejected(self):
        self.assert_invalid(lambda s: s["representation_claims"][1].update(group_id="G-A"))

    def test_missing_representation_group_rejected(self):
        self.assert_invalid(lambda s: s["representation_claims"].pop())

    def test_handwritten_yaml_statuses_rejected(self):
        for status in sorted(audit.YAML_ALLOWED_STATUSES):
            with self.subTest(status=status):
                self.assert_invalid(lambda s, status=status: s["signals"]["SIG-01"].update(status=status))


class RecordContractTest(unittest.TestCase):
    def test_every_check_and_warning_has_required_audit_fields(self):
        scenario = base_scenario()
        for group in scenario["groups"]:
            group["decision_owner"] = "OWNER-CENTRAL"
        first = evidence("CHK-05", result="A")
        second = evidence("CHK-05", result="B", source=first["quelle"],
                          locator=first["reproduzierbare_evidenz"]["locator"])
        scenario["checks"]["CHK-05"]["evidence"] = [first, second]
        report = audit.audit_scenario(scenario)
        required = {
            "id", "record_type", "pillar", "evidence_type", "verification_mode",
            "status", "observed", "expected", "real_world_effect", "limits",
        }
        for record in report["checks"] + report["warnings"] + report["signals"]:
            self.assertTrue(required <= set(record), record["id"])
            self.assertEqual(record["real_world_effect"], "NICHT_GEPRUEFT")
        self.assertTrue(all(r["record_type"] == "PRUEFUNG" for r in report["checks"]))
        self.assertTrue(all(r["record_type"] == "WARNUNG" for r in report["warnings"]))
        self.assertTrue(all(r["record_type"] == "SIGNAL" for r in report["signals"]))
        self.assertTrue(all("template_check_id" in r for r in report["checks"] + report["signals"]))

    def test_yaml_mapping_preserves_canonical_ids_and_results(self):
        self.assertEqual(list(audit.CHECK_DEFINITIONS), [
            "CHK-01", "CHK-02", "CHK-03", "CHK-04", "CHK-05", "CHK-06",
            "CHK-07", "CHK-08", "CHK-09", "CHK-10", "CHK-11", "CHK-12",
        ])
        self.assertIsNone(audit.YAML_CHECK_MAP["CHK-05"])
        self.assertEqual(audit.YAML_CHECK_MAP["CHK-06"], "CHK-05")
        self.assertEqual(audit.YAML_CHECK_MAP["CHK-12"], "CHK-11")
        self.assertEqual(audit.YAML_RESERVED_STATUSES, {"UNKNOWN", "BLOCKED", "NOT_APPLICABLE"})
        report = audit.audit_scenario(base_scenario())
        self.assertEqual([r["id"] for r in report["checks"]], list(audit.CHECK_DEFINITIONS))
        self.assertEqual(report["checks"][5]["template_check_id"], "CHK-05")
        self.assertIsNone(report["checks"][4]["template_check_id"])

    def test_module_has_no_network_or_subprocess_imports(self):
        path = pathlib.Path(audit.__file__)
        tree = ast.parse(path.read_text(encoding="utf-8"))
        roots = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                roots.add(node.module.split(".")[0])
        forbidden = {"socket", "requests", "subprocess", "urllib", "http", "ftplib"}
        self.assertEqual(roots & forbidden, set())


class ExampleAndCliTest(unittest.TestCase):
    def test_committed_example_has_expected_results(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        path = root / "examples" / "federale-resilienz-v1.1-synthetic.json"
        scenario = json.loads(path.read_text(encoding="utf-8"))
        report = audit.audit_scenario(scenario)
        records = by_id(report)
        expected = {
            "CHK-01": "PASS",
            "CHK-02": "WARN",
            "CHK-03": "PASS",
            "CHK-04": "PASS",
            "CHK-05": "OPEN_DISPUTE",
            "CHK-06": "PASS",
            "CHK-08": "NICHT_GEPRUEFT",
        }
        for check_id, status in expected.items():
            self.assertEqual(records[check_id]["status"], status, check_id)
        self.assertEqual(report["overall_status"], "OPEN_DISPUTE")
        self.assertEqual(report["real_world_effect"], "NICHT_GEPRUEFT")
        self.assertEqual(report["summary"]["checks_by_status"], {
            "PASS": 9, "WARN": 1, "FAIL": 0,
            "OPEN_DISPUTE": 1, "NICHT_GEPRUEFT": 1,
        })
        self.assertEqual(report["summary"]["warnings_by_status"], {
            "PASS": 0, "WARN": 1, "FAIL": 0,
            "OPEN_DISPUTE": 1, "NICHT_GEPRUEFT": 0,
        })
        self.assertEqual(report["summary"]["signals_by_status"], {
            "PASS": 1, "WARN": 0, "FAIL": 0,
            "OPEN_DISPUTE": 0, "NICHT_GEPRUEFT": 0,
        })

    def test_cli_exit_codes_and_output_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            scenario_path = root / "scenario.json"
            output_path = root / "report.json"
            scenario_path.write_text(json.dumps(base_scenario()), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                code = audit.main(["--scenario", str(scenario_path), "--output", str(output_path)])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output_path.read_text(encoding="utf-8"))["overall_status"],
                             "PASS_STRUCTURAL_ONLY")

            scenario = base_scenario()
            scenario["checks"]["CHK-01"]["evidence"] = []
            scenario_path.write_text(json.dumps(scenario), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(audit.main(["--scenario", str(scenario_path)]), 1)

            scenario_path.write_text("{kaputt", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(audit.main(["--scenario", str(scenario_path)]), 2)

            scenario_path.write_bytes(b"\xff\xfe")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(audit.main(["--scenario", str(scenario_path)]), 2)

    def test_documentation_contains_template_and_limits(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        path = root / "docs" / "V91-FEDERALE-RESILIENZ-V1-1-2026-12-29.md"
        text = path.read_text(encoding="utf-8")
        for check_id in audit.CHECK_DEFINITIONS:
            self.assertIn(check_id, text)
        for phrase in ("Testfall-Vorlage", "Erwartungswert", "SIMULATION != REALRUN",
                       "federale-resilienz-v1.1-synthetic.json", "OPEN_DISPUTE",
                       "YAML-Abgleich", "SIG-01", "funding_dependency_owner",
                       "BLOCKED", "NOT_APPLICABLE", "TC-30"):
            self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
