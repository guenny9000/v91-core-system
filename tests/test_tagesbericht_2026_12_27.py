"""Pinnende Tests fuer V91-TAGESBERICHT-2026-12-27.md (Morgen-Steward-Lauf
27.12.2026, voll-autonom).

Pinnt: Existenz + ASCII-pure + <8 KiB, Teile A-D, EC letzte VALID
seq 50/51 + seq 52/53 NICHT_GEPRUEFT, Regel 4 kein Duplikat-Append,
EC 6 Tage Netzfehler, DWD-Warnlage 27.12. 05:00 Uhr + Hessen NICHT
namentlich, WHO 81.0/2023, Merge #894 + Head 4130d76f,
Kettennachrechnung 54/54 chain_valid Tail fc6d3509, Teil D
REALRUN_UNKNOWN + Verfassung V163.0.0 + ein Operator-Schritt.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-27.md"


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
        self.assertIn("seq 50/51", self.flat)
        self.assertIn("seq 52/53", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)
        self.assertIn("45936.9", self.flat)
        self.assertIn("0.3", self.flat)
        self.assertIn("2026-12-23 00:15 UTC", self.flat)

    def test_ec_stoerung_und_regel4(self):
        self.assertIn("6. Tag in Folge", self.flat)
        self.assertIn("Regel 4", self.flat)
        self.assertIn("KEIN UNKNOWN-Duplikat-Append", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)
        self.assertIn("NUR LESEND", self.flat)

    def test_dwd_27_12_warnlage(self):
        self.assertIn("27.12.2026, 05:00 Uhr", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("Sturmboeen", self.flat)
        self.assertIn("100 km/h", self.flat)
        self.assertIn("NICHT namentlich genannt", self.flat)

    def test_who_katalogwert(self):
        self.assertIn("81.0", self.flat)
        self.assertIn("2023", self.flat)
        self.assertIn("JAHRWERT != LIVE", self.flat)

    def test_merge_894_und_head(self):
        self.assertIn("#894", self.flat)
        self.assertIn("564fe411", self.flat)
        self.assertIn("4130d76f", self.flat)
        self.assertIn("#858", self.flat)
        self.assertIn("d225e8ec", self.flat)

    def test_kettennachrechnung(self):
        self.assertIn("54/54 chain_valid", self.flat)
        self.assertIn("fc6d3509", self.flat)
        self.assertIn("49 VALID / 5 NICHT_GEPRUEFT", self.flat)
        self.assertIn("seq 0..53", self.flat)

    def test_teil_d_realrun_unknown(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("NORM != IST", self.flat)
        self.assertIn("Zisternenstand", self.flat)
        self.assertIn("#714", self.flat)
        self.assertIn("KEIN ballast_abbau", self.flat)


if __name__ == "__main__":
    unittest.main()
