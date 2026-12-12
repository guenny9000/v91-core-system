"""
Tests fuer docs/V91-FRIEDENSVERGLEICH-METHODIK.md (pinnend).
Verriegelt: KRITERIEN_GLEICH fuer alle Akteure, SICHERHEITSINTERESSE
!= ANGRIFFSRECHT, ANGRIFF != RECHTFERTIGUNG, KEINE_KOLLEKTIVSCHULD,
CLAIM != EVIDENCE (Bloecke 21-23 nur Gespraechsprotokoll), historische
Anker mit Quelle, #748 NUR_BETREIBER, ASCII-pure, < 8 KiB.
"""
from __future__ import annotations

import pathlib
import re
import unittest

DOC = pathlib.Path(__file__).resolve().parents[1] / "docs" / "V91-FRIEDENSVERGLEICH-METHODIK.md"


def _flat(text):
    return re.sub(r"\s+", " ", text)


class FriedensvergleichMethodikTest(unittest.TestCase):
    def setUp(self):
        self.text = DOC.read_text(encoding="utf-8")
        self.flat = _flat(self.text)

    def test_datei_und_schema(self):
        self.assertIn("V91-FRIEDENSVERGLEICH.v1", self.text)
        for kopf in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5."):
            self.assertIn(kopf, self.text)

    def test_kriterien_gleich_alle_akteure(self):
        self.assertIn("KRITERIEN_GLEICH", self.flat)
        for akteur in ("USA", "NATO", "EU", "Russland", "Ukraine"):
            self.assertIn(akteur, self.text)

    def test_sicherheitsinteresse_ist_kein_angriffsrecht(self):
        self.assertIn("SICHERHEITSINTERESSE != ANGRIFFSRECHT", self.flat)
        self.assertIn("ANGRIFF != RECHTFERTIGUNG", self.flat)

    def test_angriff_auf_ukraine_belegt(self):
        self.assertIn("24.02.2022", self.text)
        self.assertIn("ES-11/1", self.text)
        self.assertIn("141", self.text)
        self.assertIn("BELEGT", self.text)

    def test_keine_kollektivschuld(self):
        self.assertIn("KEINE_KOLLEKTIVSCHULD", self.flat)
        self.assertIn("FALSCH", self.text)

    def test_bloecke_21_23_nur_gespraechsprotokoll(self):
        self.assertIn("Bloecken 21-23", self.text)
        self.assertIn("NUR Protokoll eines Gespraechs", self.flat)
        self.assertIn("NICHT BELEGT", self.flat)

    def test_historische_anker_mit_quelle(self):
        self.assertIn("09.02.1990", self.text)
        self.assertIn("National Security Archive", self.text)
        self.assertIn("Kommersant", self.text)
        self.assertIn("Zwei-plus-Vier-Vertrag", self.flat)
        self.assertIn("1999", self.text)
        self.assertIn("2004", self.text)
        self.assertIn("2008", self.text)

    def test_bewertung_bleibt_umstritten(self):
        self.assertIn("nicht als Fakt behauptet", self.flat)

    def test_quellen_nur_betreiber(self):
        self.assertIn("#748", self.text)
        self.assertIn("NUR_BETREIBER", self.flat)
        self.assertIn("UCDP", self.text)
        self.assertIn("ReliefWeb", self.text)
        self.assertIn("ACLED", self.text)

    def test_grenzen(self):
        self.assertIn("DOKUMENTIERT != IMPLEMENTIERT", self.flat)
        self.assertIn("WIRKUNG AUSSEN", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.text)
        self.assertIn("allowlist-pflichtig", self.flat)
        self.assertIn("keine externe Datei", self.flat)

    def test_ascii_pure(self):
        for c in self.text:
            self.assertLess(ord(c), 128, repr(c))

    def test_groessenlimit(self):
        self.assertLessEqual(DOC.stat().st_size, 8192)


if __name__ == "__main__":
    unittest.main()
