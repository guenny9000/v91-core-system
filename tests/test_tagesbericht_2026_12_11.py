"""Tests fuer den V91-Tagesbericht 11.12.2026 (A/B/C/D nach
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

DOC = ROOT / "docs" / "V91-TAGESBERICHT-2026-12-11.md"
STANDARD = ROOT / "docs" / "V91-TAGESBERICHT-STANDARD.md"

def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)

class Tagesbericht20261211StrukturTest(unittest.TestCase):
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
        self.assertIn("MORGEN-STEWARD-LAUF 11.12.2026", self.flat)
        self.assertIn("24.11.2026", self.flat)

    def test_teil_a_quellenpflicht(self):
        self.assertIn("https://api.energy-charts.info/public_power", self.flat)
        self.assertIn("wettergefahren.de", self.flat)
        self.assertIn("nur Belegtes", self.flat)

    def test_schaedens_kanon(self):
        self.assertIn("SCHAEDEN", self.flat)
        self.assertIn("keine Erfolge", self.flat)

    def test_teil_a_werte_und_grenzen(self):
        self.assertIn("0.669", self.flat)
        self.assertIn("52031.3", self.flat)
        self.assertIn("VALID", self.flat)
        self.assertIn("KEINE_IMPUTATION", self.flat)
        self.assertIn("ANBIETERWERT != EIGENE MESSUNG", self.flat)

    def test_teil_b_unknown_ehrlich(self):
        self.assertIn("UNKNOWN", self.flat)
        self.assertIn("NICHT in Betrieb", self.flat)
        self.assertIn("NUR Betreiber", self.flat)

    def test_teil_b_heimat_genannt_osthessen_nicht(self):
        self.assertIn("NICHT explizit namentlich", self.flat)
        self.assertIn("KEINE automatische Schnee- oder Glatt-Zuordnung",
                      self.flat)

    def test_teil_c_head_sha_und_eigene_messung(self):
        self.assertIn("49a82833", self.flat)
        self.assertIn("95698df6", self.flat)
        self.assertIn("CI 3/3 success", self.flat)
        self.assertIn("check-runs-API", self.flat)
        self.assertIn("28/28", self.flat)
        self.assertIn("verify_chain", self.flat)

    def test_teil_c_peer_claims_ehrlich_getrennt(self):
        self.assertIn("CLAIM, NICHT V91-Messung", self.flat)

    def test_teil_d_wirkung_vor_aktivitaet(self):
        self.assertIn("WIRKUNG VOR AKTIVITAET", self.flat)
        self.assertIn("WIRKUNG AUSSEN != REGISTRIEREN INNEN", self.flat)
        self.assertIn("REALRUN_UNKNOWN != REALRUN_PASS", self.flat)
        self.assertIn("UNKNOWN", self.flat)
        self.assertIn("ballast_abbau", self.flat)

    def test_teil_d_genau_ein_betreiber_schritt(self):
        self.assertEqual(1, self.flat.count("GENAU EIN"),
                        "Teil D verlangt genau EINEN Betreiber-Schritt")
        self.assertIn("Zisternenstand-Basisablesung", self.flat)
        self.assertIn("#714", self.flat)
        self.assertIn("#101", self.flat)

    def test_teil_d_verfassungs_abgleich(self):
        self.assertIn("V163.0.0", self.flat)
        self.assertIn("NORM != IST", self.flat)
        self.assertIn("GEMERGT != WIRKUNG", self.flat)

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

    def test_keine_fiktiven_nachweise(self):
        for verbot in ("VERIFIED_NO_INTERMEDIARY", "AUDIT-SEALED",
                       "100% Autarkie", "Master-Daemon laeuft"):
            self.assertNotIn(verbot, self.flat,
                            "Fiktiver Nachweis: " + verbot)

    def test_kein_datum_in_zukunft(self):
        heute = "11.12.2026"
        self.assertIn(heute, self.flat)
        for moeglich in ("12.12.2026", "2027"):
            self.assertNotIn(moeglich, self.flat,
                             "Zukunftsdatum gefunden: " + moeglich)

if __name__ == "__main__":
    unittest.main()
