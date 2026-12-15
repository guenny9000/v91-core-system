"""Structural contract tests for the MAX-BEST early-warning design document."""
from pathlib import Path
import unittest


DOC = Path(__file__).resolve().parents[1] / "docs" / "MAX_BEST_ZIVILISATIONSZYKLUS_FRUEHWARNUNG.md"


class CivilizationEarlyWarningDocumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.content = DOC.read_text(encoding="utf-8")

    def test_all_six_signal_domains_are_present(self):
        for phrase in (
            "Macht und Rechenschaft",
            "Ressourcen und Kreislauf",
            "Wissen und Weitergabe",
            "Natur und Lebensgrundlagen",
            "Teilhabe und Zusammenhalt",
            "Warnung und Erneuerungsfaehigkeit",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.content)

    def test_reuses_existing_monitors_and_evidence_report(self):
        for path in (
            "controller/resilience_monitors.py",
            "docs/V91-REGIONAL-RESILIENCE-MONITOR.md",
            "controller/welt_friedens_monitor.py",
            "controller/evidence_report.py",
        ):
            with self.subTest(path=path):
                self.assertIn(path, self.content)

    def test_no_new_score_or_automatic_intervention(self):
        self.assertIn("Kein einzelner Indikator", self.content)
        self.assertIn("Keine Gewichtung, Rangliste oder Ampel", self.content)
        self.assertIn("niemals automatisch Sanktion", self.content)
        self.assertIn("WARNUNG != EINGRIFFSAUTORISIERUNG", self.content)

    def test_design_status_is_not_operational_claim(self):
        self.assertIn("Aktueller Stand: **DESIGN**", self.content)
        self.assertIn("weder einen laufenden Fruehwarnprozess", self.content)
        self.assertIn("DOKUMENTIERT != IMPLEMENTIERT", self.content)
        self.assertIn("GETESTET != PRODUKTIV", self.content)

    def test_non_regression_and_recovery_are_required(self):
        self.assertIn("NO_REGRESSION", self.content)
        self.assertIn("Rueckweg und Wiederherstellung", self.content)
        self.assertIn("Isolieren statt zerstoeren", self.content)


if __name__ == "__main__":
    unittest.main()
