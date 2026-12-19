"""Tests fuer den V91-Tagesbericht 19.12.2026 (A/B/C/D nach
docs/V91-TAGESBERICHT-STANDARD.md).

Pinnen: A/B/C/D-Struktur, Quellenpflicht in Teil A, ehrliches
UNKNOWN in Teil B inkl. dokumentierter Berichtsluecke 18.12.,
Head-SHA und EIGENE Messung in Teil C, WIRKUNG VOR AKTIVITAET
mit genau EINEM Betreiber-Schritt in Teil D, Grenzen (No-Kill,
FREIGABE != BERECHTIGUNG, ISOLATE_NOT_DESTROY).
BERICHT != VOLLZUG.
"""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-19.md"
STANDARD = ROOT / "docs" / "V91-TAGESBERICHT-STANDARD.md"


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class Tagesbericht20261219StrukturTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")
        cls.flat = flat(cls.text)

    def test_doc_exists_and_small(self):
        self.assertTrue(DOC.exists(), "Tagesbericht fehlt")
        self.assertLess(DOC.stat().st_size, 8 * 1024,
                        "Bericht ueberschreitet die 8-KiB-Grenze")

    def test_ascii_pure(self):
        for zeichen in self.text:
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII-Zeichen: " + repr(zeichen))

    def test_status_markiert(self):
        self.assertIn("TAGESBERICHT", self.flat)
        self.assertIn("KEIN VERTRAG", self.flat)
        self.assertIn("BERICHT != VOLLZUG", self.flat)

    def test_abcd_struktur_laut_standard(self):
        for teil in ("Teil A: Die reale Welt",
                     "Teil B: Der lokale Hebel",
                     "Teil C: Technische Evidenz",
                     "Teil D: WIRKUNG"):
            self.assertIn(teil, self.flat, "Fehlt: " + teil)
        self.assertTrue(STANDARD.exists(), "Standard fehlt")

    def test_provenienz_direktive(self):
        self.assertIn("ABEND-STEWARD-LAUF 19.12.2026", self.flat)
        self.assertIn("24.11.2026", self.flat)

    def test_messtand_head(self):
        self.assertIn("3892a834", self.flat)

    def test_teil_a_quellenpflicht(self):
        self.assertIn("https://api.energy-charts.info/public_power", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("nur Belegtes", self.flat)

    def test_schaedens_kanon(self):
        self.assertIn("SCHAEDEN", self.flat)
        self.assertIn("keine Erfolge", self.flat)

    def test_teil_a_ledgerwerte_und_grenzen(self):
        self.assertIn("0.644", self.flat)
        self.assertIn("46526.3", self.flat)
        self.assertIn("seq 42", self.flat)
        self.assertIn("seq 43", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)
        self.assertIn("ANBIETERWERT != EIGENE MESSUNG", self.flat)

    def test_teil_a_abendabruf_nicht_ingestiert(self):
        self.assertIn("NUR LESEND", self.flat)
        self.assertIn("NICHT ingestiert", self.flat)
        self.assertIn("60542", self.flat)
        self.assertIn("65.6", self.flat)
        self.assertIn("2026-12-19 17:00 UTC", self.flat)
        self.assertIn("45291.8", self.flat)
        self.assertIn("20.12. ~02:45 UTC", self.flat)

    def test_vortagsvergleich(self):
        self.assertIn("0.545", self.flat)
        self.assertIn("47819.0", self.flat)
        self.assertIn("seq 40/41", self.flat)

    def test_dwd_warnlage(self):
        self.assertIn("10:30 Uhr", self.flat)
        self.assertIn("Sturmboeen", self.flat)
        self.assertIn("Foehn", self.flat)
        self.assertIn("21:00 Uhr", self.flat)

    def test_keine_hessen_zuordnung(self):
        self.assertIn("HESSEN", self.flat)
        self.assertIn("NICHT explizit", self.flat)
        self.assertIn("KEINE automatische", self.flat)

    def test_berichtsluecke_18_12_ehrlich(self):
        self.assertIn("18.12.2026", self.flat)
        self.assertIn("KEIN Tagesbericht", self.flat)
        self.assertIn("KEINE Rueckdatierung", self.flat)

    def test_teil_b_unknown(self):
        self.assertIn("#101", self.flat)
        self.assertIn("UNKNOWN", self.flat)

    def test_teil_c_eigene_messung(self):
        self.assertIn("EIGENE Messung", self.flat)
        self.assertIn("44/44 records", self.flat)
        self.assertIn("chain_valid", self.flat)
        self.assertIn("001c29f2", self.flat)
        self.assertIn("2026-12-19T01:00:00Z", self.flat)
        self.assertIn("cbb031c3", self.flat)
        self.assertIn("6/6 success", self.flat)
        self.assertIn("CLAIM, NICHT V91-Messung", self.flat)

    def test_teil_d_wirkung_vor_aktivitaet(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("WIRKUNG VOR AKTIVITAET", self.text)
        self.assertIn("ballast_abbau", self.flat)
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("NORM != IST", self.flat)

    def test_teil_d_genau_ein_betreiber_schritt(self):
        self.assertIn("Zisternenstand-Basisablesung Alsfeld", self.flat)
        self.assertIn("Wasser-Totalizers (#714)", self.flat)
        self.assertIn("NUR Sebastian vor Ort", self.flat)


if __name__ == "__main__":
    unittest.main()
