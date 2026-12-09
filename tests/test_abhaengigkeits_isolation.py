"""
Tests fuer docs/V91-MAX-BEST-ABHAENGIGKEITS-ISOLATION.md (pinnend).
Verriegelt: DIRECTIVE != VOLLZUG, Belegpflicht fuer Lobby-Zuordnung,
NEGATIVLISTE (keine autonome Umschaltung, kein Endlos-Loop, kein
Zweit-Ledger, keine Kostentabelle als Fakt, keine
Kraeuter-substitution der Notfallversorgung), keine Eingriffe in
fremde Systeme (KEINE_FIKTIVEN_NACHWEISE, ISOLATE_NOT_DESTROY).
"""
from __future__ import annotations

import pathlib
import re
import unittest

DOC = pathlib.Path(__file__).resolve().parents[1] / "docs" / "V91-MAX-BEST-ABHAENGIGKEITS-ISOLATION.md"


def _flat(text):
    return re.sub(r"\s+", " ", text)


class AbhaengigkeitsIsolationTest(unittest.TestCase):
    def setUp(self):
        self.text = DOC.read_text(encoding="utf-8")
        self.flat = _flat(self.text)

    def test_datei_und_abschnitte(self):
        for kopf in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5.", "## 6."):
            self.assertIn(kopf, self.text)

    def test_directive_ist_nicht_vollzug(self):
        self.assertIn("DIRECTIVE != VOLLZUG", self.flat)
        self.assertIn("REVIEW != ENTSCHEIDUNG", self.flat)
        self.assertIn("VOLLLZIEHT NICHTS", self.flat)

    def test_belegpflicht_lobby_zuordnung(self):
        self.assertIn("BEHAUPTUNG != BELEG", self.flat)
        self.assertIn("erst MIT Quelle", self.flat)
        self.assertIn("#218", self.flat)

    def test_matrix_nicht_geprueft(self):
        self.assertIn("NICHT_GEPRUEFT", self.text)
        self.assertIn("ANGABEN", self.flat)

    def test_negativliste_verriegelt(self):
        self.assertIn("GPIO-Relais-Automatik", self.flat)
        self.assertIn("allowlist-pflichtig", self.flat)
        self.assertIn("OS-Timer", self.flat)
        self.assertIn("Zweit-Ledger", self.flat)

    def test_kostentabelle_ist_annahme(self):
        self.assertIn("UNGEMESSEN", self.flat)
        self.assertIn("ANNAHME != MESSUNG", self.flat)
        self.assertIn("NICHT als Fakt", self.flat)

    def test_medizin_grundversorgung_geschuetzt(self):
        self.assertIn("Menschenleben zuerst", self.flat)
        self.assertIn("keine Notfallsubstitution", self.flat)

    def test_keine_eingriffe_fremder_systeme(self):
        self.assertIn("NIEMALS Eingriffe in fremde Systeme", self.flat)
        self.assertIn("keine Sabotage fremder Systeme", self.flat)
        self.assertIn("FREIGABE != BERECHTIGUNG", self.flat)

    def test_abgrenzung_bestand(self):
        for ref in ("#785", "#782", "#525", "#218", "#519", "PURGE-STUFE1"):
            self.assertIn(ref, self.flat)

    def test_grenzen_ehrlich(self):
        self.assertIn("DOKUMENTIERT != IMPLEMENTIERT", self.flat)
        self.assertIn("WIRKUNG AUSSEN != REGISTRIEREN INNEN", self.flat)
        self.assertIn("AUTORISIERUNG != BESCHLUSS != DURCHFUEHRUNG", self.flat)


if __name__ == "__main__":
    unittest.main()
