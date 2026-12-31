"""Pinnende Tests fuer das Kultur- und Kulturlandschaftsmodul (Block 23-Erweiterung)."""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "GARTEN_EDENDORF_KULTURLANDSCHAFTSMODUL.md"

AUSFALLKATEGORIEN = (
    "Krankheiten und Epidemien",
    "Ausfall von Fachkraeften und Wissenspersonen",
    "Duerre, Frost, Hochwasser und extreme Wetterlagen",
    "Verunreinigung von Wasser, Boden oder Lebensmitteln",
    "Ernteausfaelle und Verlust von Saatgut",
    "Energie- und Versorgungsausfaelle",
    "Unterbrechung von Handelswegen",
    "Konflikte, Machtwechsel und politische Instabilitaet",
    "Verlust von Gebaeuden und Infrastruktur",
    "Ausfall digitaler Systeme und Kommunikationsnetze",
    "Verlust kultureller Traditionen und handwerklicher Faehigkeiten",
    "Generationenwechsel und gesellschaftlicher Wandel",
)


class TestKulturlandschaftsmodul(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")

    def test_doku_existiert(self):
        self.assertTrue(DOC.exists())
        self.assertGreater(DOC.stat().st_size, 6000)

    def test_doku_ascii_pure(self):
        self.text.encode("ascii")

    def test_status_zeilen(self):
        self.assertIn("IMPLEMENTIERT_AUF_MAIN", self.text)
        self.assertIn("PHYSISCHE UMSETZUNG VOR ORT: NICHT_GEPRUEFT", self.text)
        self.assertIn("WIRKUNG AUSSEN: UNKNOWN", self.text)
        self.assertIn("Absolute Vollstaendigkeit: NICHT_BEHAUPTET", self.text)

    def test_produktiv_getestet_nur_qualifiziert(self):
        self.assertIn(
            "Produktiv getestet sind Dokument und Tests in der Produktions-CI",
            self.text,
        )
        for line in self.text.splitlines():
            if "produktiv getestet" in line.lower():
                self.assertIn("Produktions-CI", line)

    def test_einordnung_bloecke_und_reuse(self):
        for needle in (
            "Block 21",
            "Block 22",
            "Block 23",
            "NO_DUPLICATE_SYSTEMS",
            "controller/garten_kompetenzregister.py",
        ):
            self.assertIn(needle, self.text)

    def test_zwoelf_ausfallkategorien(self):
        for kategorie in AUSFALLKATEGORIEN:
            self.assertIn(kategorie, self.text)

    def test_fuenfzehn_prueffragen(self):
        self.assertIn("MAX-BEST-Pruefauftrag: 15 Fragen", self.text)
        section = self.text.split("MAX-BEST-Pruefauftrag: 15 Fragen", 1)[1]
        section = section.split("## 20.", 1)[0]
        fragen = re.findall(r"^\d+\. ", section, flags=re.MULTILINE)
        self.assertEqual(len(fragen), 15)
        self.assertIn("15. Was passiert, wenn nichts veraendert wird?", self.text)

    def test_wissensbewahrung_verriegelt(self):
        for needle in (
            "mindestens zwei voneinander unabhaengige Wissenstraeger",
            "Kein Medium ist dauerhaft ohne Pflege",
            "Stufe 1 UEBERLEBENSKRITISCH",
            "Wiederholungspruefung alle 12 Monate",
        ):
            self.assertIn(needle, self.text)

    def test_prueferergaenzungen_integriert(self):
        for needle in (
            "Triage-Stufen",
            "Sorgearbeit",
            "30 Prozent der gesunden Arbeitskraefte",
            "Allmende",
            "Ostrom",
            "One Health",
            "Rotation unattraktiver Schluesselaufgaben",
            "Fail-Log",
            "Psychosoziale Belastbarkeit",
        ):
            self.assertIn(needle, self.text)

    def test_historische_beispiele_und_quellenkategorie(self):
        for needle in (
            "Petra",
            "Aflaj",
            "Angkor",
            "UNESCO",
            "externes Wissen",
            "nicht selbst vermessen",
        ):
            self.assertIn(needle, self.text)

    def test_epistemische_trennregel(self):
        for needle in (
            "HISTORISCH_BELEGT",
            "UEBERLIEFERUNG",
            "HYPOTHESE",
            "MODERNE_DEUTUNG",
        ):
            self.assertIn(needle, self.text)

    def test_honest_limits(self):
        for needle in (
            "GEMERGT != WIRKUNG",
            "UNBEKANNT != BESTANDEN",
            "UNKNOWN != PASS",
            "DOKUMENTIERT != IMPLEMENTIERT",
        ):
            self.assertIn(needle, self.text)

    def test_aenderungen_dokumentiert(self):
        self.assertIn("Aenderungen gegenueber dem Betreiber-Entwurf", self.text)
        section = self.text.split("Aenderungen gegenueber dem Betreiber-Entwurf", 1)[1]
        section = section.split("## 23.", 1)[0]
        self.assertGreaterEqual(section.count("Nachteil:"), 7)

    def test_single_points_of_failure(self):
        self.assertIn("Single Points of Failure", self.text)
        self.assertIn("an einem einzigen Tempel", self.text)


if __name__ == "__main__":
    unittest.main()
