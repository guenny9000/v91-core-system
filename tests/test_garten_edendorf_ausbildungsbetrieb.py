"""Structural contract tests for the Garten Edendorf training operations blueprint."""
from pathlib import Path
import unittest

DOC = Path(__file__).resolve().parents[1] / "docs" / "GARTEN_EDENDORF_AUSBILDUNGSBETRIEB_KOMPETENZMATRIX.md"


class TrainingOperationsBlueprintTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = DOC.read_text(encoding="utf-8")

    def test_training_levels_distinguish_attendance_from_competence(self):
        self.assertIn("Teilnahme, beobachtete Praxis und externe Qualifikation", self.content)
        self.assertIn("Ein abgehakter Lernzettel ist kein Kompetenznachweis", self.content)

    def test_critical_skills_have_redundancy_and_fallback(self):
        self.assertIn("Mindestens zwei voneinander unabhaengig eingewiesene Personen", self.content)
        self.assertIn("Ersatz-/Notfallweg", self.content)

    def test_seasonal_and_monthly_cycles_exist(self):
        for phrase in ("Winter – planen", "Fruehjahr – starten", "Sommer – pflegen", "Herbst – ernten", "Monatlicher Kurzzyklus"):
            self.assertIn(phrase, self.content)

    def test_professions_cover_livelihoods_crafts_health_and_digital(self):
        for phrase in ("regenerative Landwirtschaft", "Tischlerei", "Erste Hilfe", "Datenschutz", "Konfliktvermittlung"):
            self.assertIn(phrase, self.content)

    def test_no_fake_operational_or_competence_claims(self):
        self.assertIn("Keine Zielquote ohne Baseline", self.content)
        self.assertIn("Fehlende Werte bleiben UNKNOWN", self.content)
        self.assertIn("beweist weder einen laufenden Kursbetrieb", self.content)

    def test_regulated_work_keeps_qualification_boundaries(self):
        self.assertIn("Gesetzlich reglementierte Taetigkeiten", self.content)
        self.assertIn("werden nicht durch interne Dorfkurse ersetzt", self.content)


if __name__ == "__main__":
    unittest.main()
