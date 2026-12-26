"""Pinnende Tests fuer V91-TAGESBERICHT-2026-12-25.md (Morgen-Steward-Lauf
26.12.2026, Berichtsluecke 25.12. ehrlich dokumentiert).

Pinnt: Existenz + ASCII-pure + <8 KiB, Teile A-D, EC seq 52/53
NICHT_GEPRUEFT + letzte VALID seq 50/51, Regel 4 kein Duplikat-Append,
DWD-Warnlage 26.12. 05:00 Uhr + Hessen NICHT genannt, Merges 25.12.
(#886/#887/#888/#889), eigene Kettennachrechnung 54/54, Teil D
REALRUN_UNKNOWN + Verfassung V163.0.0 + ein Operator-Schritt.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-25.md"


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

    def test_dwd_26_12_warnlage(self):
        self.assertIn("26.12.2026", self.flat)
        self.assertIn("05:00 Uhr", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("UNWETTER", self.flat)
        self.assertIn("NICHT namentlich genannt", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)

    def test_berichtsluecke_und_merges(self):
        self.assertIn("Berichtsluecke", self.flat)
        self.assertIn("KEINE Rueckdatierung", self.flat)
        self.assertIn("Schreibdatum 26.12.", self.flat)
        for pr in ["#886", "#887", "#888", "#889"]:
            self.assertIn(pr, self.flat)
        self.assertIn("11222c2d", self.flat)

    def test_kettennachrechnung(self):
        self.assertIn("54/54 chain_valid", self.flat)
        self.assertIn("fc6d3509", self.flat)
        self.assertIn("49 VALID / 5 NICHT_GEPRUEFT", self.flat)
        self.assertIn("Nachgerechnet".lower(), self.flat.lower())

    def test_teil_d_realrun_unknown(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("NORM != IST", self.flat)
        self.assertIn("Zisternenstand", self.flat)
        self.assertIn("#714", self.flat)
        self.assertIn("KEIN ballast_abbau", self.flat)


if __name__ == "__main__":
    unittest.main()
