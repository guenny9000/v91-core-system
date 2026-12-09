"""Tests fuer den V91-Tagesbericht 09.12.2026 (A/B/C/D nach
docs/V91-TAGESBERICHT-STANDARD.md).

Pinnen: A/B/C/D-Struktur, Quellenpflicht in Teil A, ehrliches
UNKNOWN in Teil B, Head-SHA und EIGENE Messung in Teil C,
WIRKUNG VOR AKTIVITAET mit genau EINEM Betreiber-Schritt in
Teil D, Grenzen (No-Kill, FREIGABE != BERECHTIGUNG,
ISOLATE_NOT_DESTROY). BERICHT != VOLLZUG.
"""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-09.md"
STANDARD = ROOT / "docs" / "V91-TAGESBERICHT-STANDARD.md"

def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)

class Tagesbericht20261209StrukturTest(unittest.TestCase):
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
        self.assertIn("MORGEN-STEWARD-LAUF 09.12.2026", self.flat)
        self.assertIn("24.11.2026", self.flat)

    def test_teil_a_quellenpflicht(self):
        self.assertIn("https://api.energy-charts.info/public_power", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("nur Belegtes", self.flat)

    def test_schaedens_kanon(self):
        self.assertIn("SCHAEDEN", self.flat)
        self.assertIn("keine Erfolge", self.flat)

    def test_teil_a_anteil_valid_und_vortagesluecke(self):
        self.assertIn("0.424", self.flat)
        self.assertIn("VALID", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)

    def test_teil_b_unknown_ehrlich(self):
        self.assertIn("UNKNOWN", self.flat)
        self.assertIn("NICHT in Betrieb", self.flat)
        self.assertIn("NUR Betreiber", self.flat)

    def test_teil_b_heimat_genannt_osthessen_nicht(self):
        self.assertIn("RLP, SL, HE", self.flat)
        self.assertIn("NICHT explizit namentlich", self.flat)
        self.assertIn("keine Glatt-Zuordnung", self.flat)

    def test_teil_c_head_sha_und_eigene_messung(self):
        self.assertIn("a5df1f24", self.flat)
        self.assertIn("530a8edb", self.flat)
        self.assertIn("CI 3/3 success", self.flat)
        self.assertIn("check-runs-API", self.flat)
        self.assertIn("24/24", self.flat)

    def test_teil_c_peer_claims_ehrlich_getrennt(self):
        self.assertIn("CLAIM, NICHT V91-Messung", self.flat)

    def test_teil_d_wirkung_vor_aktivitaet(self):
        self.assertIn("WIRKUNG VOR AKTIVITAET", self.flat)
        self.assertIn("WIRKUNG AUSSEN != REGISTRIEREN INNEN", self.flat)
        self.assertIn("UNKNOWN", self.flat)

    def test_teil_d_genau_ein_betreiber_schritt(self):
        self.assertEqual(1, self.flat.count("GENAU EIN"),
                        "Teil D verlangt genau EINEN Betreiber-Schritt")
        self.assertIn("SOLAR-DESKTOP-01", self.flat)
        self.assertIn("#762", self.flat)

    def test_teil_d_ballastabbau_mit_quelle(self):
        self.assertIn("resource_daily_guard", self.flat)
        self.assertIn("Quelle:", self.flat)
        self.assertIn("ballast_abbau:", self.flat)
        self.assertIn("09.12.2026", self.flat)

    def test_grenzen_no_kill_und_grundversorgung(self):
        self.assertIn("GRUNDVERSORGUNG", self.flat)
        self.assertIn("NICHT verhungern", self.flat)
        self.assertIn("Vorsaetzliches Toeten ist DURCHGEHEND gesperrt",
                      self.flat)
        self.assertIn("#757", self.flat)

    def test_extern_nicht_autorisiert(self):
        self.assertIn("KEINE Berechtigung ueber fremde Systeme",
                      self.flat)
        self.assertIn("FREIGABE != BERECHTIGUNG", self.flat)
        self.assertIn("ISOLATE_NOT_DESTROY", self.flat)

    def test_kein_daemon(self):
        self.assertIn("STANDARDSKRIPTE != BERICHTSBETRIEB", self.flat)
        self.assertIn("KEIN Daemon", self.flat)

if __name__ == "__main__":
    unittest.main()
