"""Pinnende Tests fuer V91-TAGESBERICHT-2026-12-29.md (Abend-Steward-Lauf
29.12.2026, voll-autonom, ~19:00 UTC).

Pinnt: Existenz + ASCII-pure + <8 KiB, Teile A-D, EC letzte VALID seq 50/51 +
seq 52/53 NICHT_GEPRUEFT, EC 9 Tage Netzfehler + NUR-LESEND-Sonde 18:22 UTC,
Regel 4 kein Duplikat-Append, WHO 81.0/2023 unveraendert, DWD-Warnlage
29.12. (07:01 Uhr + 14:16 Uhr + Hessen 10:30 Uhr, Alsfeld nicht namentlich),
Merges #901/#902/#903/#904/#905 mit Heads, main 6d20fa41, EC-Kette 54/54 in
diesem Lauf nachgerechnet (Tail fc6d3509), #858 Betreiber-Entscheid,
26 offene Issues, Teil D REALRUN_UNKNOWN + Verfassung V163.0.0 + ein
Operator-Schritt.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-29.md"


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

    def test_datum_kein_rueckdatierung(self):
        self.assertIn("Schreibdatum: 2026-12-29", self.flat)
        self.assertIn("Berichtstag: 2026-12-29", self.flat)
        self.assertIn("KEINE Rueckdatierung", self.flat)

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
        self.assertIn("9. Tag in Folge", self.flat)
        self.assertIn("18:22 UTC", self.flat)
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
        self.assertIn("29.12.2026 07:01 Uhr", self.flat)
        self.assertIn("14:16 Uhr", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("Bft 10-11", self.flat)
        self.assertIn("30-50 l/qm", self.flat)
        self.assertIn("Hessen-Regionalbericht 29.12. 10:30 Uhr", self.flat)
        self.assertIn("Alsfeld NICHT namentlich", self.flat)
        self.assertIn("RISIKEN sind keine Erfolge", self.flat)

    def test_stand_29_12_merges(self):
        for token in ["#901", "7518cde7", "215dd4e9", "#902", "5273219",
                      "433760f2", "#903", "b101d0e7", "cfb7b998", "#904",
                      "abb63a5d", "019e664e", "#905", "57e0e013", "6d20fa41"]:
            self.assertIn(token, self.flat)

    def test_ec_kette_dieser_lauf(self):
        self.assertIn("54/54 chain_valid", self.flat)
        self.assertIn("fc6d3509", self.flat)
        self.assertIn("DIESEM Lauf", self.flat)
        self.assertIn("49 VALID / 5 NICHT_GEPRUEFT", self.flat)
        self.assertIn("verify_chain", self.flat)

    def test_offene_prs_issues_220(self):
        self.assertIn("#858", self.flat)
        self.assertIn("a3ac1327", self.flat)
        self.assertIn("e5f7d1da", self.flat)
        self.assertIn("7282a727", self.flat)
        self.assertIn("de58a660", self.flat)
        self.assertIn("26 offene Issues", self.flat)
        self.assertIn("8176588607", self.flat)
        self.assertIn("KEINE Fremd-Fiktionen", self.flat)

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
        self.assertIn("#492 Stufe 7", self.flat)
        self.assertIn("#899-Rest", self.flat)


if __name__ == "__main__":
    unittest.main()
