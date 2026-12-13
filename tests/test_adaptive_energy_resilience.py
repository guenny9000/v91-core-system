"""Pinnende Doku-Tests fuer docs/V91_ADAPTIVE_ENERGY_RESILIENCE.md.

Pinnen: EINE kanonische Status-Taxonomie (KEINE zweite), REUSE-Anker zum
Bestand, fuenf Betriebszustaende, Technologie-Screening ohne Sieger,
Schutzregeln (keine Schaltbefugnis) und Ehrlichkeitsregeln
(UNKNOWN / NICHT_GEPRUEFT, kein Betriebsclaim).
EIN DOKUMENT != EIN BETRIEB.
"""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91_ADAPTIVE_ENERGY_RESILIENCE.md"
REFERENZ_DOKS = (
    ROOT / "docs" / "GARTEN_EDENDORF_REGIONAL_RESILIENCE.md",
    ROOT / "docs" / "GARTEN_EDENDORF_WIESENWISSEN_BNE.md",
)
REUSE_MODULE = (
    "controller/energie_bedarf.py",
    "controller/emergency_supply.py",
    "controller/wasserrueckhalt_bilanz.py",
    "controller/kalibrierungs_bruecke.py",
    "controller/max_best_rechner.py",
)


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class AdaptiveEnergieResilienzTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")
        cls.flat = flat(cls.text)

    def test_dokument_existiert(self):
        self.assertTrue(DOC.is_file(), "Dokument fehlt")
        self.assertGreater(len(self.text), 15000)

    def test_keine_zweite_status_taxonomie(self):
        self.assertIn("KEINE eigene Status-Taxonomie", self.flat)
        for verboten in ("| UNKNOWN |", "| ASSUMPTION |", "| MEASURED |",
                         "| TESTED |", "| VERIFIED |", "| DOCUMENTED |"):
            self.assertNotIn(verboten, self.text, "Zweit-Taxonomie: " + verboten)

    def test_kanonische_statuswerte(self):
        for status in ("[VISION]", "[DESIGN]", "[IMPLEMENTIERT]", "[GETESTET]",
                       "[VERIFIZIERT]", "[PRODUKTIV]", "[AUDITIERT]"):
            self.assertIn(status, self.flat, "Fehlt: " + status)

    def test_reuse_anker_genannt(self):
        for modul in REUSE_MODULE:
            self.assertIn(modul, self.flat, "REUSE-Anker fehlt: " + modul)

    def test_reuse_module_existieren(self):
        if not (ROOT / "controller").is_dir():
            self.skipTest("controller/ fehlt (isolierter Doku-Kontext)")
        for modul in REUSE_MODULE:
            self.assertTrue((ROOT / modul).is_file(), "REUSE-Ziel fehlt: " + modul)

    def test_referenz_dokumente_existieren(self):
        for pfad in REFERENZ_DOKS:
            self.assertTrue(pfad.is_file(), "Verweisziel fehlt: " + pfad.name)

    def test_fuenf_betriebszustaende(self):
        for zustand in ("NORMAL", "SPARBETRIEB", "INSELBETRIEB",
                        "NOTVERSORGUNG", "WIEDERANLAUF"):
            self.assertIn(zustand, self.flat, "Zustand fehlt: " + zustand)

    def test_technologie_screening_ohne_sieger(self):
        for tech in ("Photovoltaik", "Windenergie", "Wasserkraft",
                     "Batteriespeicher", "Wasserstoff", "Kernenergie"):
            self.assertIn(tech, self.flat, "Technologie fehlt: " + tech)
        self.assertIn("keine Rangliste", self.flat)

    def test_keine_schaltbefugnis(self):
        self.assertIn("allowlist-pflichtig", self.flat)
        self.assertIn("FREIGABE != BERECHTIGUNG", self.flat)
        self.assertRegex(self.flat, r"improvisierte R\w+ckspeisung")

    def test_ueberbrueckungsdauer_abgeleitet_nicht_geschaetzt(self):
        self.assertRegex(self.flat, r"berbr\w+ckungsdauer")
        self.assertIn("controller/energie_bedarf.py", self.flat)
        self.assertIn("NICHT_GEPRUEFT", self.flat)

    def test_versicherbarkeit_und_haftung(self):
        self.assertIn("Versicherbarkeit", self.flat)
        self.assertIn("Haftung", self.flat)

    def test_selbstbindung(self):
        self.assertIn("Selbstbindung", self.flat)
        self.assertIn("kein Anlagenentwurf", self.flat)

    def test_keine_betriebsbehauptung(self):
        for verboten in ("ist krisenfest", "Krisenfestigkeit ist", "Daemon"):
            self.assertNotIn(verboten, self.flat, "Betriebsclaim: " + verboten)


if __name__ == "__main__":
    unittest.main()
