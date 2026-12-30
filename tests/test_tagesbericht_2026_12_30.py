"""Pinnende Tests fuer V91-TAGESBERICHT-2026-12-30.md (Abend-Steward 30.12.)."""
from __future__ import annotations

import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-30.md"


class TestTagesbericht20261230(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")

    def test_doku_existiert_klein_ascii(self):
        self.assertTrue(DOC.exists())
        self.assertLess(DOC.stat().st_size, 8192)
        self.text.encode("ascii")

    def test_teile_abcd_vorhanden(self):
        for teil in ("Teil A", "Teil B", "Teil C", "Teil D"):
            self.assertIn(teil, self.text)

    def test_teil_d_ehrlich_unknown(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.text)
        self.assertIn("KEIN ballast_abbau", self.text)
        self.assertIn("V163.0.0", self.text)
        self.assertIn("Zisternenstand-Basisablesung Alsfeld", self.text)
        self.assertIn("Wasser-Totalizer #714", self.text)

    def test_teil_a_datenstaende(self):
        self.assertIn("seq 50/51", self.text)
        self.assertIn("45936.9", self.text)
        self.assertIn("2026-12-23T00:15Z", self.text)
        self.assertIn("11. Tag", self.text)
        self.assertIn("30.12.2026 12:21 Uhr", self.text)
        self.assertIn("KEINE_IMPUTATION", self.text)

    def test_teil_c_kette(self):
        self.assertIn("54/54 chain_valid", self.text)
        self.assertIn("fc6d3509", self.text)

    def test_teil_b_merges_heute(self):
        for pr in ("#907", "#908", "#909", "#910"):
            self.assertIn(pr, self.text)
        self.assertIn("#858", self.text)

    def test_keine_rueckdatierung(self):
        self.assertIn("2026-12-30", self.text)
        self.assertNotIn("2026-12-29 (Abend", self.text)


if __name__ == "__main__":
    unittest.main()
