"""Tests fuer die relative Rundungstoleranz in controller/markdown_audit.py
(ZUSATZ 28.11.2026; Einordnung in docs/V91-MARKDOWN-AUDIT.md).

Ehrliche Einordnung: RUNDUNG != FEHLER, HEURISTIK != WAHRHEIT,
SYNTHETISCH != MESSUNG; alle Testtexte sind synthetische Fixtures.
"""
import pathlib
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller.markdown_audit import (  # noqa: E402
    _effektive_toleranz,
    audit_text,
    main,
)

MODUL = pathlib.Path(__file__).resolve().parents[1] / "controller" / "markdown_audit.py"

# Fixe Toleranz 0.05 wuerde hier einen False Positive melden:
# 1234.5 + 0.1 = 1234.6, angegeben gerundet 1235 (diff 0.4).
TABELLE_GROSS_GERUNDET = (
    "| Posten | Ausgang | Veraenderung | Neu |\n"
    "|---|---|---|---|\n"
    "| Energie | 1234,5 | +0,1 | 1235 |\n"
)

TABELLE_GROSS_ECHT_FEHLER = (
    "| Posten | Ausgang | Veraenderung | Neu |\n"
    "|---|---|---|---|\n"
    "| Energie | 1234,5 | +10,0 | 1235 |\n"
)

TABELLE_KLEIN_FEHLER = (
    "| Posten | Ausgang | Veraenderung | Neu |\n"
    "|---|---|---|---|\n"
    "| Bildung | 10,0 | +3,0 | 14,0 |\n"
)

SUMMEN_GROSS_GERUNDET = (
    "| Posten | Betrag |\n"
    "|---|---|\n"
    "| A | 500,25 |\n"
    "| B | 500,25 |\n"
    "| Summe | 1000,5 |\n"
)


class EffektiveToleranzTests(unittest.TestCase):
    def test_max_von_absolut_und_relativ(self) -> None:
        self.assertEqual(_effektive_toleranz(0.05, 0.005, 10.0), 0.05)
        self.assertAlmostEqual(_effektive_toleranz(0.05, 0.0005, 1234.6), 0.6173, places=4)
        self.assertAlmostEqual(_effektive_toleranz(0.05, 0.0005, 152.9), 0.07645, places=6)

    def test_relativ_null_stellt_absolut_verhalten_wieder_her(self) -> None:
        self.assertEqual(_effektive_toleranz(0.05, 0.0, 1234.6), 0.05)


class RelativeToleranzVerhaltenTests(unittest.TestCase):
    def test_grosser_gerundeter_wert_kein_false_positive(self) -> None:
        # Standard (relativ 0.5 %): keine Meldung, denn RUNDUNG != FEHLER.
        self.assertEqual(audit_text(TABELLE_GROSS_GERUNDET), [])

    def test_mit_relativ_null_bleibt_der_alte_befund(self) -> None:
        # Abwaertskompatibel: relativ_anteil=0 -> fixe Toleranz -> Fund.
        funde = audit_text(TABELLE_GROSS_GERUNDET, relativ_anteil=0.0)
        self.assertEqual(len(funde), 1)
        self.assertEqual(funde[0]["rule"], "ZEILEN_RECHENFEHLER")

    def test_grosser_echter_rechenfehler_bleibt_fund(self) -> None:
        funde = audit_text(TABELLE_GROSS_ECHT_FEHLER)
        self.assertEqual(len(funde), 1)
        self.assertEqual(funde[0]["rule"], "ZEILEN_RECHENFEHLER")

    def test_kleiner_rechenfehler_bleibt_fund(self) -> None:
        funde = audit_text(TABELLE_KLEIN_FEHLER)
        self.assertEqual(len(funde), 1)

    def test_summenzeile_gross_gerundet_kein_false_positive(self) -> None:
        # 500.25 + 500.25 = 1000.5 exakt; mit gerundetem 1001 waere diff
        # 0.5 <= max(0.05, 0.5% * 1000.5 = 5.0) -> kein Fund.
        text = SUMMEN_GROSS_GERUNDET.replace("1000,5", "1001")
        self.assertEqual(audit_text(text), [])

    def test_summenzeile_echter_fehler_bleibt_fund(self) -> None:
        text = SUMMEN_GROSS_GERUNDET.replace("1000,5", "900")
        funde = audit_text(text)
        self.assertEqual(len(funde), 1)
        self.assertEqual(funde[0]["rule"], "SUMMENZEILE_ABWICHUNG")


class FailClosedTests(unittest.TestCase):
    def test_negative_relativ_anteil_valueerror(self) -> None:
        with self.assertRaises(ValueError):
            audit_text("Text", relativ_anteil=-0.001)

    def test_cli_negative_relativ_exit_2(self) -> None:
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
            fh.write("Text")
            name = fh.name
        try:
            proc = subprocess.run(
                [sys.executable, str(MODUL), name, "--toleranz-relativ", "-0.1"],
                capture_output=True, text=True,
            )
        finally:
            pathlib.Path(name).unlink(missing_ok=True)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("INPUT_ERROR", proc.stdout)

    def test_cli_relativ_null_zeigt_fund(self) -> None:
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
            fh.write(TABELLE_GROSS_GERUNDET)
            name = fh.name
        try:
            proc = subprocess.run(
                [sys.executable, str(MODUL), name, "--toleranz-relativ", "0"],
                capture_output=True, text=True,
            )
        finally:
            pathlib.Path(name).unlink(missing_ok=True)
        self.assertEqual(proc.returncode, 1)


class DokuPinTests(unittest.TestCase):
    """Doku-pinnend (Regel #547: umbruch-normalisiert)."""

    def test_doku_dokumentiert_relative_toleranz(self) -> None:
        import re
        doc = (
            pathlib.Path(__file__).resolve().parents[1]
            / "docs"
            / "V91-MARKDOWN-AUDIT.md"
        )
        self.assertTrue(doc.exists())
        text = re.sub(r"\s+", " ", doc.read_text(encoding="utf-8"))
        self.assertIn("relative Rundungstoleranz", text)
        self.assertIn("RUNDUNG != FEHLER", text)
        self.assertIn("einheitenblind", text)
        self.assertIn("0.05 %", text)


if __name__ == "__main__":
    unittest.main()
