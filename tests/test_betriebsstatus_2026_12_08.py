"""
Tests fuer docs/V91-BETRIEBSSTATUS-2026-12-08.md (pinnend).
Verriegelt: SOFTWARE-BETRIEB als belegt, PRODUCTION/WIRKUNG AUSSEN
bleibt NICHT_GEPRUEFT (KEIN Fiktionsstatus), Nachreichbares
blockiert den Betrieb NICHT, Betreiber-Punkte bleiben benannt
(KEINE_FIKTIVEN_NACHWEISE, ISOLATE_NOT_DESTROY).
"""
from __future__ import annotations

import pathlib
import re
import unittest

DOC = pathlib.Path(__file__).resolve().parents[1] / "docs" / "V91-BETRIEBSSTATUS-2026-12-08.md"


def _flat(text):
    """Zeilenumbruch-normalisierte Sicht (Phrasen duerfen umbrechen)."""
    return re.sub(r"\s+", " ", text)


class BetriebsstatusTest(unittest.TestCase):
    def setUp(self):
        self.text = DOC.read_text(encoding="utf-8")
        self.flat = _flat(self.text)

    def test_datei_existiert_und_abschnitte(self):
        for kopf in ("## A) BETRIEB", "## B) NACHREICHBAR", "## C) NUR BETREIBER"):
            self.assertIn(kopf, self.text)

    def test_software_betrieb_belegt(self):
        self.assertIn("SOFTWARE-BETRIEB", self.text)
        self.assertIn("BETRIEB, belegt", _flat(self.text))

    def test_production_bleibt_nicht_geprueft(self):
        self.assertIn("PRODUCTION / WIRKUNG AUSSEN: NICHT_GEPRUEFT", _flat(self.text))
        self.assertNotIn("PRODUCTION: VERIFIZIERT", self.flat)
        self.assertIn("CLAIM != EVIDENCE", self.flat)

    def test_nachreichbar_blockiert_nicht(self):
        # Umbruch-normalisiert: die Regel darf ueber Zeilen umbrechen.
        self.assertIn("BLOCKIERT != OFFEN != NACHREICHBAR", self.flat)
        self.assertIn("blockiert den Betrieb NICHT", self.flat)

    def test_betreiberpunkte_benannt(self):
        for issue in ("#239", "#581", "#101", "#103"):
            self.assertIn(issue, self.flat)

    def test_kein_punkt_geloescht_geschwaecht(self):
        self.assertIn("ISOLATE_NOT_DESTROY", self.flat)
        self.assertIn("NO_RULE_WEAKENING", self.flat)

    def test_zeilenumbruch_robust(self):
        self.assertIn("Betrieb laeuft weiter", self.flat)


if __name__ == "__main__":
    unittest.main()
