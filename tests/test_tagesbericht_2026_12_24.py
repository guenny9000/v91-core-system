"""
Pinnende Tests fuer V91-TAGESBERICHT-2026-12-24.md (Morgen-Steward-Lauf
25.12.2026, Berichtsluecke 24.12. ehrlich dokumentiert).

Pinnt: Existenz + ASCII-pure + <8 KiB, Teile A-D, EC seq 52/53
NICHT_GEPRUEFT + letzte VALID seq 50/51, Regel 4 kein Duplikat-Append,
DWD-Warnlage 25.12. 07:00 Uhr + Hessen NICHT genannt, Berichtsluecke,
Teil D REALRUN_UNKNOWN + Verfassung V163.0.0 + ein Operator-Schritt.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-24.md"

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

    def test_ec_ledger_seq(self):
        self.assertIn("seq 52/53", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)
        self.assertIn("seq 50/51", self.flat)
        self.assertIn("45936.9", self.flat)
        self.assertIn("0.3", self.flat)
        self.assertIn("2026-12-23 00:15 UTC", self.flat)

    def test_regel4_kein_duplikat_append(self):
        self.assertIn("Regel 4", self.flat)
        self.assertIn("KEIN UNKNOWN-Duplikat-Append", self.flat)
        self.assertIn("KEIN_Ersatzwert", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)
        self.assertIn("NUR LESEND", self.flat)

    def test_dwd_25_12_warnlage(self):
        self.assertIn("25.12.2026", self.flat)
        self.assertIn("07:00 Uhr", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("UNWETTER", self.flat)
        self.assertIn("NICHT namentlich genannt", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)

    def test_berichtsluecke_dokumentiert(self):
        self.assertIn("Berichtsluecke", self.flat)
        self.assertIn("KEINE Rueckdatierung", self.flat)
        self.assertIn("PR #878", self.flat)

    def test_teil_d_unknown_und_verfassung(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("ballast_abbau", self.flat)
        self.assertIn("Zisternenstand", self.flat)

    def test_messtand_und_head(self):
        self.assertIn("243ad8ec", self.flat)
        self.assertIn("1d95e113", self.flat)
        self.assertIn("c4e02d2b", self.flat)
        self.assertIn("fc6d3509", self.flat)

if __name__ == "__main__":
    unittest.main()
