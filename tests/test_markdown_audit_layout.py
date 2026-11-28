"""Tests: LAYOUT-Praezisierung des Zeilenrechen-Checks (28.11.2026).

Anlass: Betreiber-Relay eines Fremd-Agenten-Outputs, der an seinem
eigenen, NICHT im V91-Bestand vorhandenen Werkzeug (controller/
ai_output_auditor.py im fremden Workspace vibe-xl) False Positives
bei Wachstums-Tabellen demonstrierte. Nachmessung am V91-Bestand:
controller/markdown_audit.py hatte dieselbe positionsblinde
Schwaeche (Spalten 2-4 wurden ohne Kopfkonvention als
Ausgang/Delta/Neu gedeutet). Fix: Delta-Spalten-Erkennung in der
KOPFZEILE, positionrelativ gerechnet, Prozentzellen NICHT GEPRUEFT.
ABGELEHNT aus dem Fremd-Entwurf: magische Zahlen-Heuristiken
(abs(b) < 50 ...), UNSOURCED_NUMBER-Check (Quellen-NENNUNG !=
Quellen-BELEG; BEHAUPTET != BELEGT), Severity-Welt ERROR/WARNING.
"""
from __future__ import annotations

import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "controller"))
from markdown_audit import audit_text, _delta_spalte  # noqa: E402


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


class JahreszahlenKopfTests(unittest.TestCase):
    """Kopf | Bereich | 2023 | Veraenderung | 2024 | wird gerechnet."""

    def test_jahreszahlen_kopf_fund_bei_abweichung(self) -> None:
        text = (
            "| Bereich | 2023 | Veraenderung | 2024 |\n"
            "|---|---|---|---|\n"
            "| Bildung | 100,0 | +10,0 | 111,0 |\n"
        )
        funde = audit_text(text)
        self.assertEqual(len(funde), 1)
        self.assertEqual(funde[0]["rule"], "ZEILEN_RECHENFEHLER")
        self.assertIn("100.0", funde[0]["detail"])
        self.assertIn("111.0", funde[0]["detail"])

    def test_jahreszahlen_kopf_konsistent_kein_fund(self) -> None:
        text = (
            "| Bereich | 2023 | Veraenderung | 2024 |\n"
            "|---|---|---|---|\n"
            "| Soziales | 180,5 | +12,3 | 192,8 |\n"
        )
        self.assertEqual(audit_text(text), [])


class OhneKopfkonventionUngeprueftTests(unittest.TestCase):
    """Layout ohne Ausgang/Delta/Neu-Kopf bleibt NICHT GEPRUEFT."""

    def test_wachstumstabelle_ungeprueft(self) -> None:
        # Vor dem Fix: False Positive '45.2 + (42.1) = 87.3, angegeben -6.9'
        text = (
            "| Sektor | 2023 | 2024 | Wachstum |\n"
            "|---|---|---|---|\n"
            "| Automotive | 45,2 | 42,1 | -6,9% |\n"
        )
        self.assertEqual(audit_text(text), [])

    def test_multiplikations_layout_ungeprueft(self) -> None:
        # Vor dem Fix: False Positive '300.0 + (15.0) = 315.0, angegeben 4.5'
        text = (
            "| Erkrankung | Patienten | Kosten/Patient | Gesamt |\n"
            "|---|---|---|---|\n"
            "| Herzinfarkt | 300.000 | 15.000 | 4,5 |\n"
        )
        self.assertEqual(audit_text(text), [])

    def test_marktanteil_layout_ungeprueft(self) -> None:
        # Vor dem Fix: False Positive '25.0 + (16.7) = 41.7, angegeben 45.0'
        text = (
            "| Unternehmen | Umsatz | Marktanteil | Wachstum |\n"
            "|---|---|---|---|\n"
            "| Microsoft | 25,0 | 16,7% | +45% |\n"
        )
        self.assertEqual(audit_text(text), [])


class ProzentzellenUngeprueftTests(unittest.TestCase):
    """Prozentzellen werden nicht addiert (PROZENT != ABSOLUT)."""

    def test_prozent_delta_ungeprueft(self) -> None:
        text = (
            "| Posten | Ausgang | Veraenderung | Neu |\n"
            "|---|---|---|---|\n"
            "| Kita | 100,0 | +12,3% | 200,0 |\n"
        )
        self.assertEqual(audit_text(text), [])

    def test_prozent_in_endzelle_ungeprueft(self) -> None:
        text = (
            "| Posten | Ausgang | Delta | Neu |\n"
            "|---|---|---|---|\n"
            "| Kita | 100,0 | 20,0 | 50% |\n"
        )
        self.assertEqual(audit_text(text), [])


class PositionRelativeDeltaSpalteTests(unittest.TestCase):
    """Konvention wird positionrelativ geprueft, nicht fix Spalte 2-4."""

    def test_delta_spalte_position_4_fund(self) -> None:
        text = (
            "| Posten | Region | Ausgang | Delta | Neu |\n"
            "|---|---|---|---|---|\n"
            "| Kita | Nord | 150,9 | 2,0 | 153,0 |\n"
        )
        funde = audit_text(text)
        self.assertEqual(len(funde), 1)
        self.assertEqual(funde[0]["rule"], "ZEILEN_RECHENFEHLER")
        self.assertIn("152.9", funde[0]["detail"])
        self.assertIn("153.0", funde[0]["detail"])

    def test_delta_spalte_position_4_konsistent(self) -> None:
        text = (
            "| Posten | Region | Ausgang | Delta | Neu |\n"
            "|---|---|---|---|---|\n"
            "| Kita | Nord | 150,9 | 2,0 | 152,9 |\n"
        )
        self.assertEqual(audit_text(text), [])

    def test_summenzeile_bei_jahreszahlenkopf_kein_zeilenfund(self) -> None:
        # Die Gesamt-Zeile darf KEINEN ZEILEN_RECHENFEHLER ausloesen
        # (Summenzeilen-Skip); ihre Spaltenwerte sind hier zusaetzlich
        # konsistent, damit auch Regel 3 schweigt.
        text = (
            "| Bereich | 2023 | Veraenderung | 2024 |\n"
            "|---|---|---|---|\n"
            "| Bildung | 10,0 | +2,0 | 12,0 |\n"
            "| Jugend | 20,0 | +4,0 | 24,0 |\n"
            "| Gesamt | 30,0 | 6,0 | 36,0 |\n"
        )
        funde = audit_text(text)
        self.assertEqual(funde, [])

    def test_delta_spalte_helper(self) -> None:
        self.assertEqual(
            _delta_spalte(["Bereich", "2023", "Veraenderung", "2024"]), 2
        )
        self.assertEqual(
            _delta_spalte(["Posten", "Ausgang", "Delta", "Neu"]), 2
        )
        self.assertEqual(
            _delta_spalte(["Posten", "Region", "Ausgang", "Delta", "Neu"]),
            3,
        )
        self.assertIsNone(
            _delta_spalte(["Sektor", "2023", "2024", "Wachstum"])
        )
        self.assertIsNone(
            _delta_spalte(["Erkrankung", "Patienten", "Kosten/Patient",
                           "Gesamt"])
        )


class SummenpruefungBleibtTests(unittest.TestCase):
    """Regel 3 (Summenzeile) bleibt unabhaengig von der Kopfkonvention."""

    def test_summenzeile_ohne_konvention_weiterhin_erkannt(self) -> None:
        text = (
            "| Bereich | Betrag |\n"
            "|---|---|\n"
            "| Gesundheit | 5,0 |\n"
            "| Bildung | 4,0 |\n"
            "| Verwaltung | 3,0 |\n"
            "| Infrastruktur | 2,0 |\n"
            "| Gesamt | 15,1 |\n"
        )
        funde = audit_text(text)
        summen = [f for f in funde if f["rule"] == "SUMMENZEILE_ABWICHUNG"]
        self.assertEqual(len(summen), 1)
        self.assertIn("14.0", summen[0]["detail"])
        self.assertIn("15.1", summen[0]["detail"])

    def test_keine_konvention_kein_fund_und_kein_pass(self) -> None:
        # Schweigen != Fehler, PASS != BELEG: ungeprueft heisst [].
        text = (
            "| Sektor | 2023 | 2024 | Wachstum |\n"
            "|---|---|---|---|\n"
            "| Automotive | 45,2 | 42,1 | -6,9% |\n"
            "| Chemie | 28,7 | 29,5 | +2,8% |\n"
        )
        self.assertEqual(audit_text(text), [])


if __name__ == "__main__":
    unittest.main()
