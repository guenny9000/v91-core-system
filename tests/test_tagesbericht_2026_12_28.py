"""Pinnende Tests fuer V91-TAGESBERICHT-2026-12-28.md (Morgen-Steward-Lauf
29.12.2026, voll-autonom; schliesst die Berichtsluecke, weil der
Abend-Steward 28.12. 19:00 UTC keinen Tagesbericht lieferte).

Pinnt: Existenz + ASCII-pure + <8 KiB, Teile A-D, KEINE Rueckdatierung
(Schreibdatum 29.12., Berichtstag 28.12.), EC letzte VALID seq 50/51 +
seq 52/53 NICHT_GEPRUEFT, EC 8 Tage Netzfehler, Regel 4 kein
Duplikat-Append, WHO 81.0/2023, DWD-Warnlage 29.12. 05:00 Uhr +
Hessen NICHT namentlich, Merge #900 + Head b2b1d2eb + main 52fc5793,
ethos_gate-Nachmessung NICHT uebernommen, #858 Betreiber-Entscheid,
Teil D REALRUN_UNKNOWN + Verfassung V163.0.0 + ein Operator-Schritt.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-28.md"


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

    def test_keine_rueckdatierung(self):
        self.assertIn("Schreibdatum: 2026-12-29", self.flat)
        self.assertIn("Berichtstag: 2026-12-28", self.flat)
        self.assertIn("KEINE Rueckdatierung", self.flat)
        self.assertIn("Berichtsluecke", self.flat)

    def test_ec_ledger_seq(self):
        self.assertIn("seq 50/51", self.flat)
        self.assertIn("seq 52/53", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)
        self.assertIn("45936.9", self.flat)
        self.assertIn("0.3", self.flat)
        self.assertIn("2026-12-23 00:15 UTC", self.flat)
        self.assertIn("#876", self.flat)
        self.assertIn("#880", self.flat)

    def test_ec_stoerung_und_regel4(self):
        self.assertIn("8. Tag in Folge", self.flat)
        self.assertIn("Regel 4", self.flat)
        self.assertIn("KEIN UNKNOWN-Duplikat-Append", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)
        self.assertIn("NUR-LESEND-Sonde", self.flat)
        self.assertIn("NICHT erfunden", self.flat)

    def test_who_katalogwert(self):
        self.assertIn("81.0", self.flat)
        self.assertIn("2023", self.flat)
        self.assertIn("JAHRWERT != LIVE", self.flat)
        self.assertIn("KEIN neuer Record", self.flat)

    def test_dwd_warnlage(self):
        self.assertIn("29.12.2026, 05:00 Uhr", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("90 km/h", self.flat)
        self.assertIn("110 km/h", self.flat)
        self.assertIn("NICHT namentlich genannt", self.flat)
        self.assertIn("RISIKEN sind keine Erfolge", self.flat)

    def test_stand_28_12_merges(self):
        self.assertIn("#900", self.flat)
        self.assertIn("b2b1d2eb", self.flat)
        self.assertIn("52fc5793", self.flat)
        self.assertIn("325388d8", self.flat)
        self.assertIn("issuecomment-8150617026", self.flat)
        self.assertIn("issuecomment-8155618063", self.flat)

    def test_ethos_gate_nachmessung(self):
        self.assertIn("ethos_gate", self.flat)
        self.assertIn("NICHT uebernommen", self.flat)
        self.assertIn("issuecomment-8171537478", self.flat)
        self.assertIn("worm_ledger.py", self.flat)

    def test_offene_prs_und_kette(self):
        self.assertIn("#858", self.flat)
        self.assertIn("a3ac1327", self.flat)
        self.assertIn("e5f7d1da", self.flat)
        self.assertIn("7282a727", self.flat)
        self.assertIn("de58a660", self.flat)
        self.assertIn("54/54 chain_valid", self.flat)
        self.assertIn("fc6d3509", self.flat)
        self.assertIn("NICHT neu nachgerechnet", self.flat)

    def test_teil_d_realrun_unknown(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("KEIN ballast_abbau", self.flat)
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("NORM != IST", self.flat)
        self.assertIn("GEMERGT != WIRKUNG", self.flat)
        self.assertIn("Zisternenstand-Basisablesung", self.flat)
        self.assertIn("#714", self.flat)
        self.assertIn("#101", self.flat)
        self.assertIn("claim, source, date", self.flat)


if __name__ == "__main__":
    unittest.main()
