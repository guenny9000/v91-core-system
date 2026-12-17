"""Tests fuer den V91-Tagesbericht 17.12.2026 (A/B/C/D nach
docs/V91-TAGESBERICHT-STANDARD.md).

Pinnen: A/B/C/D-Struktur, Quellenpflicht in Teil A, ehrliches
UNKNOWN in Teil B inkl. dokumentierter Berichtsluecke 14.-16.12.,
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

DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-17.md"
STANDARD = ROOT / "docs" / "V91-TAGESBERICHT-STANDARD.md"


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class Tagesbericht20261217StrukturTest(unittest.TestCase):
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
        self.assertIn("ABEND-STEWARD-LAUF 17.12.2026", self.flat)
        self.assertIn("24.11.2026", self.flat)

    def test_messtand_head(self):
        self.assertIn("fbf5ecf0", self.flat)

    def test_teil_a_quellenpflicht(self):
        self.assertIn("https://api.energy-charts.info/public_power", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("nur Belegtes", self.flat)

    def test_schaedens_kanon(self):
        self.assertIn("SCHAEDEN", self.flat)
        self.assertIn("keine Erfolge", self.flat)

    def test_teil_a_werte_und_grenzen(self):
        self.assertIn("0.718", self.flat)
        self.assertIn("49600.9", self.flat)
        self.assertIn("seq 39", self.flat)
        self.assertIn("seq 38", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)
        self.assertIn("ANBIETERWERT != EIGENE MESSUNG", self.flat)

    def test_vortagsvergleich(self):
        self.assertIn("0.645", self.flat)
        self.assertIn("seq 36", self.flat)

    def test_dwd_warnlage(self):
        self.assertIn("18:49 Uhr", self.flat)
        self.assertIn("SUEDOSTEN", self.flat)
        self.assertIn("GLAETTE", self.flat)

    def test_keine_hessen_zuordnung(self):
        self.assertIn("HESSEN", self.flat)
        self.assertIn("NICHT explizit", self.flat)
        self.assertIn("KEINE", self.flat)
        self.assertIn("automatische Frost- oder Glaetteis-Zuordnung", self.flat)

    def test_berichtsluecke_14_bis_16_12_ehrlich(self):
        self.assertIn("Berichtsluecke ehrlich", self.flat)
        self.assertIn("14.12., 15.12. und 16.12.2026", self.flat)
        self.assertIn("KEINE Rueckdatierung", self.flat)

    def test_teil_b_unknown(self):
        self.assertIn("#101", self.flat)
        self.assertIn("UNKNOWN", self.flat)

    def test_teil_c_eigene_messung(self):
        self.assertIn("EIGENE Messung", self.flat)
        self.assertIn("verify_chain", self.flat)
        self.assertIn("40/40 records", self.flat)
        self.assertIn("2026-12-17T00:45:00Z", self.flat)
        self.assertIn("1becb157", self.flat)
        self.assertIn("3/3 success", self.flat)
        self.assertIn("CLAIM, NICHT V91-Messung", self.flat)

    def test_teil_d_wirkung_vor_aktivitaet(self):
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("WIRKUNG VOR AKTIVITAET", self.text)
        self.assertIn("ballast_abbau", self.flat)
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("NORM != IST", self.flat)

    def test_genau_ein_betreiber_schritt(self):
        self.assertEqual(
            self.flat.count("GENAU EIN benannter pruefbarer Betreiber-Schritt"),
            1, "Es muss genau EIN Operator-Schritt benannt sein")
        self.assertIn("Zisternenstand-Basisablesung", self.flat)
        self.assertIn("#714", self.flat)

    def test_grenzen_kanon(self):
        self.assertIn("FREIGABE != BERECHTIGUNG", self.flat)
        self.assertIn("ISOLATE_NOT_DESTROY", self.flat)
        self.assertIn("KEIN Daemon", self.flat)
        self.assertIn("NICHT erfrieren", self.flat)

    def test_kein_fiktiver_zaehler(self):
        self.assertNotIn("Zisternenstand:", self.flat.replace(
            "Zisternenstand-Basisablesung", ""))
        self.assertNotIn("Keimrate", self.flat)


if __name__ == "__main__":
    unittest.main()
