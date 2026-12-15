"""Structural contract tests for the practical circular-skills learning module."""
from pathlib import Path
import unittest


DOC = Path(__file__).resolve().parents[1] / "docs" / "GARTEN_EDENDORF_BILDUNG_KREISLAUF_KRISENKOMPETENZ.md"


class CircularSkillsLearningModuleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = DOC.read_text(encoding="utf-8")

    def test_grass_feed_manure_soil_cycle(self):
        for phrase in ("Wiese -> Mahd -> Heu/Futter", "Mist/Kompost", "Bodenaufbau"):
            self.assertIn(phrase, self.content)

    def test_first_aid_is_certified_and_refreshed(self):
        self.assertIn("anerkannten Erste-Hilfe-Kurs", self.content)
        self.assertIn("Auffrischung", self.content)

    def test_hunting_is_voluntary_and_legal(self):
        self.assertIn("Jagd als freiwillige Fachrichtung", self.content)
        self.assertIn("Jagdschein", self.content)
        self.assertIn("Wildbrethygiene", self.content)

    def test_no_ammunition_or_weapon_construction_instructions(self):
        self.assertIn("nicht im Dorfkurs hergestellt oder veraendert", self.content)
        self.assertIn("Keine Anleitung zum Bau von Armbruesten", self.content)

    def test_metrics_require_real_data(self):
        self.assertIn("sonst UNKNOWN", self.content)
        self.assertIn("Keine Entnahme von Wildtieren ohne rechtliche Befugnis", self.content)


if __name__ == "__main__":
    unittest.main()
