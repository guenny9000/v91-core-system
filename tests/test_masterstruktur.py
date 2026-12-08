"""
Tests fuer docs/V91-MAX-BEST-MASTERSTRUKTUR.md (pinnend).
Verriegelt: Leitlinie mit ANGABE != MESSUNG-Diziplin, NEGATIVLISTE
(keine psutil-Schaetzung, kein Endlos-Loop, keine autonome
Umschaltung, kein Zweit-Ledger), Eingriffe bleiben allowlist-
pflichtig, Abgrenzung zu Bestandsdokumenten
(NO_DUPLICATE, KEINE_FIKTIVEN_NACHWEISE).
"""
from __future__ import annotations

import pathlib
import re
import unittest

DOC = pathlib.Path(__file__).resolve().parents[1] / "docs" / "V91-MAX-BEST-MASTERSTRUKTUR.md"


def _flat(text):
    return re.sub(r"\s+", " ", text)


class MasterstrukturTest(unittest.TestCase):
    def setUp(self):
        self.text = DOC.read_text(encoding="utf-8")
        self.flat = _flat(self.text)

    def test_datei_und_abschnitte(self):
        for kopf in ("## 0.", "## 1.", "## 2.", "## 3.", "## 4.", "## 5."):
            self.assertIn(kopf, self.text)

    def test_zielwerte_sind_angaben(self):
        self.assertIn("ANGABE != MESSUNG", self.flat)
        self.assertIn("Zielwert 2027 (ANGABE)", self.text)

    def test_negativliste_verriegelt(self):
        self.assertIn("10 W pro % CPU", self.flat)
        self.assertIn("UNGEMESSEN", self.flat)
        self.assertIn("Endlos-Loop", self.flat)
        self.assertIn("Zweit-Ledger", self.flat)

    def test_eingriffe_allowlist_pflichtig(self):
        self.assertIn("allowlist-pflichtig", self.flat)
        self.assertIn("FAIL-CLOSED", self.text)

    def test_laststufen_abc(self):
        self.assertIn("Stufe A immer aktiv", self.flat)
        self.assertIn("Stufe B nur bei", self.flat)
        self.assertIn("Stufe C", self.text)

    def test_kein_zweiter_rechner(self):
        self.assertIn("KEINE zweite Rechnung", self.flat)
        self.assertIn("NO_DUPLICATE", self.flat)

    def test_abgrenzung_bestand(self):
        for ref in ("#543/#544", "#550", "#525", "#782", "#519", "#780"):
            self.assertIn(ref, self.flat)

    def test_grenzen_ehrlich(self):
        self.assertIn("DOKUMENTIERT != IMPLEMENTIERT", self.flat)
        self.assertIn("WIRKUNG AUSSEN != REGISTRIEREN INNEN", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)

    def test_keine_pauschalfreigabe(self):
        self.assertIn("KEINE Pauschalfreigabe", self.flat)
        self.assertIn("AUTORISIERUNG != BESCHLUSS != DURCHFUEHRUNG", self.flat)


if __name__ == "__main__":
    unittest.main()
