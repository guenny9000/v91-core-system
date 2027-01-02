"""Tests fuer controller/module_contracts.py (Issue #526, unittest, stdlib-only)."""
import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from controller import uas_record
from controller import evidence_report
from controller.module_contracts import (
    NICHT_GEPRUEFT,
    MODULE_CONTRACTS_VERSION,
    ModuleContractError,
    list_module_ids,
    validate_contract_definitions,
    build_module_record,
    build_module_evidence_report,
    self_check,
)

SHA = "a" * 64


def make_record(module_id, **overrides):
    base = dict(
        module_id=module_id,
        action_id="test-" + module_id,
        hypothesis="Testvermerk fuer " + module_id,
        evidence=[SHA].copy(),
        unknowns=["Test-unknown"],
        pr_ref="#526",
        vibe_mark="CXXVII",
        commit_sha="0" * 40,
    )
    base.update(overrides)
    return build_module_record(**base)


class ContractDefinitionsTest(unittest.TestCase):
    def test_exactly_three_authorized_modules(self):
        self.assertEqual(list_module_ids(), ("M-DIGITAL", "M-ENERGIE", "M-RESSOURCEN"))

    def test_definitions_are_fail_closed_valid(self):
        ok, errors = validate_contract_definitions()
        self.assertTrue(ok, errors)

    def test_definitions_pin_autonomy_boundary(self):
        ok, _ = validate_contract_definitions()
        self.assertTrue(ok)
        from controller.module_contracts import _MODULES
        for module_id in list_module_ids():
            self.assertTrue(_MODULES[module_id]["autonomie_grenze"].strip())


class BuildModuleRecordTest(unittest.TestCase):
    def test_record_is_valid_v113_hypothesis(self):
        record = make_record("M-ENERGIE")
        self.assertEqual(record["schema_version"], uas_record.SCHEMA_VERSION_V113)
        self.assertEqual(record["cycle_stage"], "HYPOTHESIS")
        valid, errors = uas_record.validate_record(record)
        self.assertTrue(valid, errors)

    def test_all_three_modules_produce_valid_records(self):
        for module_id in list_module_ids():
            valid, errors = uas_record.validate_record(make_record(module_id))
            self.assertTrue(valid, module_id + ": " + "; ".join(errors))

    def test_unknown_module_rejected(self):
        with self.assertRaises(ModuleContractError):
            make_record("M-ERFUNDEN")

    def test_no_evidence_without_unknown_rejected(self):
        with self.assertRaises(ModuleContractError):
            make_record("M-ENERGIE", evidence=[], unknowns=[])

    def test_no_evidence_with_unknown_allowed(self):
        record = make_record("M-ENERGIE", evidence=[], unknowns=["Messwerte NICHT VERFUEGBAR"])
        valid, errors = uas_record.validate_record(record)
        self.assertTrue(valid, errors)
        self.assertEqual(record["evidence"], [])
        self.assertTrue(record["unknowns"])

    def test_invalid_evidence_reference_rejected(self):
        with self.assertRaises(ModuleContractError):
            make_record("M-ENERGIE", evidence=["glaub mir einfach"])

    def test_structurally_valid_ledger_reference_accepted(self):
        record = make_record("M-ENERGIE", evidence=["ledger::messreihe-01"])
        valid, errors = uas_record.validate_record(record)
        self.assertTrue(valid, errors)

    def test_record_has_no_authorization_and_no_execution(self):
        record = make_record("M-DIGITAL")
        self.assertNotIn("authorization", record)
        self.assertEqual(record["cycle_stage"], "HYPOTHESIS")
        # DETECTION != AUTHORIZATION: kein Aktor-Feld, kein Ausfuehrungszustand
        self.assertNotIn("execution", json.dumps(record))

    def test_record_ci_is_honestly_unknown(self):
        record = make_record("M-ENERGIE")
        self.assertEqual(record["ci_checks"]["overall_status"], "UNKNOWN")

    def test_record_carries_operator_follow_up(self):
        record = make_record("M-RESSOURCEN")
        fups = record["follow_up_checks"]
        self.assertTrue(any(f["status"] == "OPEN" for f in fups))
        self.assertTrue(all("Betreiber" in f["description"] for f in fups if f["status"] == "OPEN"))


class EvidenceReportBridgeTest(unittest.TestCase):
    def test_subject_carries_module_id(self):
        report = build_module_evidence_report(
            "M-ENERGIE",
            items=[{"claim": "Zisternenstand erfasst", "status": "BELEGT", "evidence": ["ledger::zisterne-01"]}],
            producer="test",
        )
        self.assertEqual(report["subject"], "module_contracts:M-ENERGIE")
        ok, reason = evidence_report.verify_report(report)
        self.assertTrue(ok, reason)

    def test_belegt_without_evidence_rejected(self):
        with self.assertRaises(ModuleContractError):
            build_module_evidence_report(
                "M-ENERGIE",
                items=[{"claim": "wirklich wahr", "status": "BELEGT"}],
                producer="test",
            )

    def test_nicht_geprueft_item_passes(self):
        report = build_module_evidence_report(
            "M-DIGITAL",
            items=[{"claim": "Recovery-Zeit gemessen", "status": NICHT_GEPRUEFT}],
            producer="test",
        )
        ok, reason = evidence_report.verify_report(report)
        self.assertTrue(ok, reason)

    def test_unknown_module_rejected_for_report(self):
        with self.assertRaises(ModuleContractError):
            build_module_evidence_report("M-ERFUNDEN", items=[{"claim": "x", "status": NICHT_GEPRUEFT}], producer="test")


class SelfCheckTest(unittest.TestCase):
    def test_self_check_passes_and_stays_honest(self):
        ok, result = self_check()
        self.assertTrue(ok, result["definition_errors"])
        self.assertEqual(result["mechanism"], "getestet")
        self.assertEqual(result["reale_messreihe"], NICHT_GEPRUEFT)
        self.assertEqual(sorted(result["modules"].keys()), list(list_module_ids()))
        for module_id, entry in result["modules"].items():
            self.assertEqual(entry["reale_messreihe"], NICHT_GEPRUEFT)
            self.assertTrue(entry["record_schema_konform"], module_id)
            self.assertTrue(entry["evidence_report_ok"], module_id)

    def test_cli_self_check_exit_zero(self):
        here = os.path.dirname(os.path.abspath(__file__))
        proc = subprocess.run(
            [sys.executable, os.path.join(os.path.dirname(here), "controller", "module_contracts.py"), "--self-check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["reale_messreihe"], NICHT_GEPRUEFT)

    def test_cli_list_modules(self):
        here = os.path.dirname(os.path.abspath(__file__))
        proc = subprocess.run(
            [sys.executable, os.path.join(os.path.dirname(here), "controller", "module_contracts.py"), "--list"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertEqual(json.loads(proc.stdout)["module_ids"], list(list_module_ids()))


class VersionPinTest(unittest.TestCase):
    def test_version_string_is_pinned(self):
        self.assertEqual(MODULE_CONTRACTS_VERSION, "v91.module_contracts.v1")


if __name__ == "__main__":
    unittest.main()
