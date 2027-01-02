#!/usr/bin/env python3
"""Tests fuer controller/module_contract_export.py (Issue #526-Rest).

ERGAENZUNG zum Bestandsvalidator controller/module_contracts.py: der
Export stellt sicher, dass nur validierte Nachweisbloecke als UAS-113-
Vertrag bzw. EvidenceReport die Repos verlassen. Alle Fixtures sind
SYNTHETIC_TEST_DATA und niemals eine reale Messung
(SYNTHETISCH != MESSUNG, EXPORT != MESSUNG). pytest-kompatibel und
ohne pytest lauffaehig. NUR eigene Erzeugung, keine Dateien
(Dauerregel #525)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from module_contract_export import (  # noqa: E402
    EXPORT_VERSION,
    ModuleContractExportError,
    export_modul_record,
    export_modul_evidence_report,
    self_check,
)
from module_contract_export import _fixture  # noqa: E402  (nur fuer Tests)
import uas_record  # noqa: E402
import evidence_report  # noqa: E402

SYNTHETIC_TEST_DATA = True


def belegt_fixture(domaene: str) -> dict:
    block = _fixture(domaene)
    block["status"] = "BELEGT"
    block["quelle"]["referenz"] = "ledger::messreihe-synthetic"
    return block


class FailClosedTest(unittest.TestCase):
    def test_invalid_block_is_rejected(self):
        schlecht = _fixture("energie")
        del schlecht["quelle"]  # Pflichtfeld weg
        with self.assertRaises(ModuleContractExportError):
            export_modul_record(schlecht, "energie", "a1", "h", "#PR", "C", "0" * 40)

    def test_unknown_domain_is_rejected(self):
        with self.assertRaises(ModuleContractExportError):
            export_modul_record(_fixture("energie"), "erfunden", "a1", "h", "#PR", "C", "0" * 40)

    def test_domain_contradiction_is_rejected(self):
        # echter Widerspruch: fehlerquote ohne Nenner
        block = _fixture("digital")
        del block["ergebnis"]["fehlerquote_nenner"]
        with self.assertRaises(ModuleContractExportError):
            export_modul_record(block, "digital", "a1", "h", "#PR", "C", "0" * 40)


class RecordExportTest(unittest.TestCase):
    def test_export_is_valid_v113_hypothesis_record(self):
        record = export_modul_record(_fixture("energie"), "energie", "a1", "h", "#PR", "C", "0" * 40)
        self.assertEqual(record["schema_version"], uas_record.SCHEMA_VERSION_V113)
        self.assertEqual(record["cycle_stage"], "HYPOTHESIS")
        valid, errors = uas_record.validate_record(record)
        self.assertTrue(valid, errors)

    def test_all_three_domains_export_valid_records(self):
        for domaene in ("energie", "digital", "kreislauf"):
            record = export_modul_record(_fixture(domaene), domaene, "a-" + domaene, "h", "#PR", "C", "0" * 40)
            valid, errors = uas_record.validate_record(record)
            self.assertTrue(valid, domaene + ": " + "; ".join(errors))

    def test_unknown_block_has_no_evidence_but_mandatory_unknown(self):
        record = export_modul_record(_fixture("kreislauf"), "kreislauf", "a1", "h", "#PR", "C", "0" * 40)
        self.assertEqual(record["evidence"], [])
        self.assertTrue(record["unknowns"])

    def test_belegt_block_carries_quelle_referenz_as_evidence(self):
        record = export_modul_record(belegt_fixture("energie"), "energie", "a1", "h", "#PR", "C", "0" * 40)
        self.assertEqual(record["evidence"], ["ledger::messreihe-synthetic"])
        self.assertEqual(record["unknowns"], [])

    def test_record_has_no_authorization_and_no_execution(self):
        record = export_modul_record(_fixture("digital"), "digital", "a1", "h", "#PR", "C", "0" * 40)
        self.assertNotIn("authorization", record)
        self.assertNotIn("execution", json.dumps(record))

    def test_rollback_not_available_maps_honestly(self):
        record = export_modul_record(_fixture("energie"), "energie", "a1", "h", "#PR", "C", "0" * 40)
        self.assertFalse(record["rollback"]["available"])
        self.assertEqual(record["rollback"]["procedure"], "NOT_AVAILABLE")

    def test_follow_up_carries_naechste_pruefung(self):
        record = export_modul_record(_fixture("energie"), "energie", "a1", "h", "#PR", "C", "0" * 40)
        fup = record["follow_up_checks"][0]
        self.assertEqual(fup["status"], "OPEN")
        self.assertIn("echte Datenquelle verbinden", fup["description"])
        self.assertIn("BETREIBER", fup["description"])

    def test_ci_stays_honestly_unknown(self):
        record = export_modul_record(_fixture("digital"), "digital", "a1", "h", "#PR", "C", "0" * 40)
        self.assertEqual(record["ci_checks"]["overall_status"], "UNKNOWN")


class EvidenceReportExportTest(unittest.TestCase):
    def test_subject_carries_module_id_and_verifies(self):
        report = export_modul_evidence_report(_fixture("energie"), producer="test")
        self.assertEqual(report["subject"], "module_contracts_export:MOD-ENERGIE-EXPORT")
        ok, reason = evidence_report.verify_report(report)
        self.assertTrue(ok, reason)

    def test_belegt_requires_and_carries_evidence(self):
        report = export_modul_evidence_report(belegt_fixture("digital"), producer="test")
        self.assertEqual(report["items"][0]["status"], "BELEGT")
        self.assertEqual(report["items"][0]["evidence"], ["ledger::messreihe-synthetic"])

    def test_nicht_verfuegbar_maps_to_unknown_never_invented(self):
        block = _fixture("kreislauf")
        block["status"] = "NICHT VERFUEGBAR"
        report = export_modul_evidence_report(block, producer="test")
        self.assertEqual(report["items"][0]["status"], "UNKNOWN")

    def test_invalid_block_rejected_for_report(self):
        schlecht = _fixture("energie")
        schlecht["status"] = "ERFUNDEN"  # nicht in der Taxonomie
        with self.assertRaises(ModuleContractExportError):
            export_modul_evidence_report(schlecht, producer="test")


class SelfCheckTest(unittest.TestCase):
    def test_self_check_passes_and_stays_honest(self):
        ok, result = self_check()
        self.assertTrue(ok, json.dumps(result))
        self.assertEqual(result["mechanismus"], "getestet")
        self.assertEqual(result["reale_messung"], "NICHT_GEPRUEFT")
        for domaene, entry in result["domaenen"].items():
            self.assertTrue(entry["record_schema_konform"], domaene)
            self.assertTrue(entry["evidence_report_ok"], domaene)
            self.assertEqual(entry["reale_messung"], "NICHT_GEPRUEFT")

    def test_cli_self_check_exit_zero(self):
        here = os.path.dirname(os.path.abspath(__file__))
        proc = subprocess.run(
            [sys.executable, os.path.join(os.path.dirname(here), "controller", "module_contract_export.py"), "--self-check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["reale_messung"], "NICHT_GEPRUEFT")


class VersionPinTest(unittest.TestCase):
    def test_version_string_is_pinned(self):
        self.assertEqual(EXPORT_VERSION, "v91.module_contract_export.v1")

    def test_bestand_wird_nicht_verdoppelt(self):
        # NO_DUPLICATE_SYSTEMS: der Export definiert keinen zweiten
        # Validator und keine zweite Status-Taxonomie.
        import module_contract_export as mce
        self.assertFalse(hasattr(mce, "validiere_modul"))
        self.assertFalse(hasattr(mce, "MODULE_STATUSSE"))


if __name__ == "__main__":
    unittest.main()
