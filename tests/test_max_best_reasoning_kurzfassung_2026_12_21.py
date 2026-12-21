"""Tests fuer die MAX-BEST-Reasoning-Kurzfassung (21.12.2026).

Pinnen: Existenz + ASCII-pure + <8 KiB, zehn Regeln, Evidenz-Labels,
UNKNOWN-Sonde, Reality Boundary, Verweis auf den Volltext (PR #868).
KURZFASSUNG != VERTRAG, KURZFASSUNG != ZWEITE_QUELLE.
"""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DOC = ROOT / "docs" / "standards" / "MAX_BEST_SUSTAINABLE_REASONING_CONTRACT_KURZFASSUNG.md"
FULL = ROOT / "docs" / "standards" / "MAX_BEST_SUSTAINABLE_REASONING_CONTRACT.md"


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class KurzfassungTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")
        cls.flat = flat(cls.text)

    def test_doc_exists_small_ascii(self):
        self.assertTrue(DOC.exists(), "Kurzfassung fehlt")
        self.assertLess(DOC.stat().st_size, 8 * 1024)
        for z in self.text:
            self.assertTrue(ord(z) < 128, "Nicht-ASCII: " + repr(z))

    def test_zehn_regeln(self):
        for kw in ["Sinnvoll denken", "Nachhaltigkeit", "Langfristigkeit", "Alternativen", "Belege", "Resilienz", "Fairness", "Zusammenarbeit", "Lernen", "Wirkungskontrolle"]:
            self.assertIn(kw, self.flat)

    def test_evidenz_labels(self):
        for label in ["VERIFIED", "DOCUMENTED", "ESTIMATE", "HYPOTHESIS", "UNKNOWN", "DISPUTED"]:
            self.assertIn(label, self.flat)

    def test_unknown_wird_niemals_zu_null(self):
        self.assertIn("UNKNOWN wird niemals zu 0", self.flat)

    def test_reality_boundary(self):
        self.assertIn("Trainingsalgorithmen", self.flat)
        self.assertIn("MAX_BEST_SUSTAINABLE_REASONING_CONTRACT.md", self.flat)

    def test_ki_kooperation_kein_bestandteil(self):
        self.assertIn("noch keine globale Funktion", self.flat)

    def test_v91_rollenteilung(self):
        self.assertIn("AGATHON", self.flat)
        self.assertIn("CLAIM != EVIDENCE", self.flat)

    def test_volltext_exists(self):
        self.assertTrue(FULL.exists(), "Volltext (PR #868) fehlt auf diesem Branch")


if __name__ == "__main__":
    unittest.main()
