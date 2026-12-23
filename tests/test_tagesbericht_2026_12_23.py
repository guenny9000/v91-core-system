"""Pinnende Tests fuer V91-TAGESBERICHT-2026-12-23.md (Abend-Steward-Lauf 23.12.2026).

Pinnt: Existenz + ASCII-pure + <8 KiB, Teile A-D, Ledger seq 50/51,
Abend-Abruf 16:15/16:30 UTC NUR LESEND, DWD 23.12., Teil D
REALRUN_UNKNOWN + Verfassung V163.0.0 + ein Operator-Schritt.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-23.md"


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class TagesberichtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")
        cls.flat = flat(cls.text)

    def test_doc_exists_small_ascii(self):
        self.assertTrue(DOC.exists())
        self.assertLess(DOC.stat().st_size, 8 * 1024)
        for z in self.text:
            self.assertTrue(ord(z) < 128, "Nicht-ASCII: " + repr(z))

    def test_teile_abcd(self):
        for teil in ["Teil A", "Teil B", "Teil C", "Teil D"]:
            self.assertIn(teil, self.flat)

    def test_ledger_seq_50_51(self):
        self.assertIn("0.3", self.flat)
        self.assertIn("45936.9", self.flat)
        self.assertIn("seq 50", self.flat)
        self.assertIn("seq 51", self.flat)
        self.assertIn("2026-12-23 00:15 UTC", self.flat)

    def test_abendabruf_nur_lesend(self):
        self.assertIn("16:15/16:30 UTC", self.flat)
        self.assertIn("65930.1", self.flat)
        self.assertIn("66573.5", self.flat)
        self.assertIn("68.4", self.flat)
        self.assertIn("NUR LESEND", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)

    def test_dwd_23_12(self):
        self.assertIn("23.12.2026", self.flat)
        self.assertIn("11:21 Uhr", self.flat)
        self.assertIn("NICHT namentlich genannt", self.flat)

    def test_teil_d_unknown_und_verfassung(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("ballast_abbau", self.flat)
        self.assertIn("Zisternenstand", self.flat)

    def test_messtand_und_head(self):
        self.assertIn("a881a856", self.flat)
        self.assertIn("ebece4968e9843687fde87a2e29754a00bd5acfa275962442ca52e42b2c13cd4", self.flat)
        self.assertIn("9ad9153b", self.flat)


if __name__ == "__main__":
    unittest.main()
