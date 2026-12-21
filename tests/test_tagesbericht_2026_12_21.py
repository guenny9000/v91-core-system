#!/usr/bin/env python3
"""Pinnende Tests fuer V91-TAGESBERICHT-2026-12-21.md (Abend-Steward-Lauf 21.12.2026).

Pinnt: Existenz + ASCII-pure + <8 KiB, Teile A-D, Ledger seq 46/47,
Abend-Abruf NUR LESEND, DWD 21.12., Berichtsluecke 20.12., Teil D
REALRUN_UNKNOWN + Verfassung V163.0.0 + ein Operator-Schritt.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-21.md"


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

    def test_ledger_seq_46_47(self):
        self.assertIn("0.285", self.flat)
        self.assertIn("45700.1", self.flat)
        self.assertIn("seq 46", self.flat)
        self.assertIn("seq 47", self.flat)
        self.assertIn("2026-12-21 00:15 UTC", self.flat)

    def test_abendabruf_nur_lesend(self):
        self.assertIn("17:15 UTC", self.flat)
        self.assertIn("65262.7", self.flat)
        self.assertIn("30.5", self.flat)
        self.assertIn("NUR LESEND", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)

    def test_dwd_21_12(self):
        self.assertIn("21.12.2026", self.flat)
        self.assertIn("NICHT namentlich genannt", self.flat)

    def test_berichtsluecke_20_12(self):
        self.assertIn("20.12.2026", self.flat)
        self.assertIn("KEIN", self.flat)
        self.assertIn("Rueckdatierung", self.flat)

    def test_teil_d_unknown_und_verfassung(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("ballast_abbau", self.flat)
        self.assertIn("Zisternenstand", self.flat)

    def test_messtand_und_head(self):
        self.assertIn("4d66661f", self.flat)
        self.assertIn("1f55bd7d", self.flat)


if __name__ == "__main__":
    unittest.main()
