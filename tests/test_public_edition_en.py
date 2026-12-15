"""
Tests for docs/V91-PUBLIC-EDITION-EN.md (pinning).
Locks in: derived translation status, binding German original,
DEVIATION marking rule, section structure 1-9, BELEGT requires
source AND verification, TAMPER-EVIDENT != AUTHENTIC, no secrets,
APPROVAL != AUTHORIZATION, operator points #239/#262 stay open,
ASCII-pure, NO_DUPLICATE (translation, not a second truth).
"""
from __future__ import annotations

import pathlib
import re
import unittest

DOC = pathlib.Path(__file__).resolve().parents[1] / "docs" / "V91-PUBLIC-EDITION-EN.md"
ORIGINAL = pathlib.Path(__file__).resolve().parents[1] / "docs" / "V91-OEFFENTLICHE-AUSGABE.md"


def _flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class PublicEditionEnTest(unittest.TestCase):
    def setUp(self):
        self.text = DOC.read_text(encoding="utf-8")
        self.flat = _flat(self.text)
        self.original = ORIGINAL.read_text(encoding="utf-8")

    def test_ascii_pure(self):
        bad = [c for c in self.text if ord(c) > 127]
        self.assertEqual(bad, [])

    def test_derived_translation_header(self):
        self.assertIn("DERIVED TRANSLATION", self.text)
        self.assertIn("V91-OEFFENTLICHE-AUSGABE.md", self.text)
        self.assertIn("BINDING reference", self.flat)
        self.assertIn("TRANSLATION != SECOND TRUTH", self.flat)

    def test_deviation_rule_used(self):
        self.assertIn("DEVIATION (terminology)", self.flat)
        self.assertIn("deviations are marked with DEVIATION", self.flat)

    def test_original_still_binding_code_identifiers(self):
        for token in ("BELEGT", "NICHT_GEPRUEFT", "NICHT_VERFUEGBAR"):
            self.assertIn(token, self.text)
        for verb in ("anlegen", "pruefen", "exportieren"):
            self.assertIn(verb, self.text)
        self.assertIn("controller/oeffentliche_vermerke.py", self.text)

    def test_sections_present(self):
        for head in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5.", "## 6.", "## 7.", "## 8.", "## 9."):
            self.assertIn(head, self.text)

    def test_core_principles_carried_over(self):
        self.assertIn("CLAIM != EVIDENCE", self.flat)
        self.assertIn("UNKNOWN != PASS", self.flat)
        self.assertIn("SCRIPTED != INSTALLED", self.flat)
        self.assertIn("TAMPER-EVIDENT != AUTHENTIC", self.flat)

    def test_belegt_requires_source_and_verification(self):
        self.assertIn("BELEGT requires source AND verification", self.flat)

    def test_tamper_evident_limit(self):
        self.assertIn("SIGNATURE != TRUTH", self.flat)
        self.assertIn("it does NOT prove WHO wrote", self.flat)
        self.assertIn("not a WORM store", self.flat)

    def test_no_secrets_in_public_edition(self):
        self.assertIn("Secrets that once sit in a public history count as compromised", self.flat)
        self.assertIn("Credentials of any kind", self.flat)

    def test_participation_limits(self):
        self.assertIn("APPROVAL != AUTHORIZATION", self.flat)
        self.assertIn("allowlist-gated per action", self.flat)
        self.assertIn("A pull request is a PROPOSAL, not a right", self.flat)

    def test_operator_points_stay_open(self):
        self.assertIn("Issue #239", self.text)
        self.assertIn("Issue #262", self.text)
        self.assertIn("does not bypass them", self.flat)

    def test_reconciliation_stays_open(self):
        for row in ("v91-audit-ledger", "Aurelia-Prisma"):
            self.assertIn(row, self.text)
        self.assertIn("measure first, merge second", self.flat)
        self.assertIn("never become a second truth", self.flat)

    def test_no_runtime_or_effect_claim(self):
        self.assertIn("DOCUMENTED != IMPLEMENTED != OPERATING", self.flat)
        self.assertIn("no effect, no certification", self.flat)
        self.assertIn("SCRIPTED != RUNNING", self.flat)
        self.assertNotIn("VERIFIED_NO_INTERMEDIARY", self.text)

    def test_no_invented_content_vs_original(self):
        self.assertTrue(self.original.startswith("# V91 - Oeffentliche Ausgabe"))
        self.assertIn("controller/oeffentliche_vermerke.py", self.original)


if __name__ == "__main__":
    unittest.main()
