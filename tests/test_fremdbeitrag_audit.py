"""Tests fuer controller/fremdbeitrag_audit.py (Fremd-Entwurf-Aufnahme
28.11.2026, Einordnung in docs/V91-FREMDBEITRAG-AUDIT-PRUEFER.md).

Ehrliche Einordnung: HINWEIS != BEWEIS, SCAN != GARANTIE,
SYNTHETISCH != MESSUNG; die Testtexte sind synthetische Fixtures und
sagen NICHTS ueber reale Beitraege aus.
"""
import pathlib
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller.fremdbeitrag_audit import (  # noqa: E402
    EXIT_FINDINGS,
    EXIT_INPUT_ERROR,
    EXIT_OK,
    audit_text,
    find_ankuendigungsluecken,
    find_tabellen_rechenluecken,
    main,
    parse_german_number,
)

MODUL = pathlib.Path(__file__).resolve().parents[1] / "controller" / "fremdbeitrag_audit.py"

TABELLE_OK = (
    "| Position | Ausgang | Veraenderung | Neu |\n"
    "|---|---|---|---|\n"
    "| Energie | 10,0 | +3,0 | 13,0 |\n"
    "| Bildung | 5,0 | +4,0 | 9,0 |\n"
)

TABELLE_FEHLER = (
    "| Position | Ausgang | Veraenderung | Neu |\n"
    "|---|---|---|---|\n"
    "| Energie | 10,0 | +3,0 | 14,0 |\n"
    "| Bildung | 5,0 | +4,0 | 9,0 |\n"
)

TABELLE_OHNE_KONVENTION = (
    "| Staat | Gini | Governance | Stress |\n"
    "|---|---|---|---|\n"
    "| Beispiel A | 0.60 | 8.0 | 0.88 |\n"
    "| Beispiel B | 0.45 | 10.0 | 0.95 |\n"
)


class ZahlenParseTests(unittest.TestCase):
    def test_deutsche_und_englische_formate(self) -> None:
        self.assertEqual(parse_german_number("150,9 Mrd. Euro"), 150.9)
        self.assertEqual(parse_german_number("1.234,56 Mio."), 1234.56)
        self.assertEqual(parse_german_number("12.34"), 12.34)
        self.assertEqual(parse_german_number("-5,5"), -5.5)
        self.assertEqual(parse_german_number("+3,0"), 3.0)

    def test_keine_zahl_fail_open_none(self) -> None:
        self.assertIsNone(parse_german_number("abc"))
        self.assertIsNone(parse_german_number(""))
        self.assertIsNone(parse_german_number("nicht numerisch"))


class AnkuendigungsTests(unittest.TestCase):
    def test_ankuendigung_ohne_codeblock(self) -> None:
        text = "Hier ist ein echtes Pruefwerkzeug fuer KI-Antworten, das alles aufdeckt."
        funde = find_ankuendigungsluecken(text)
        self.assertEqual(len(funde), 1)
        self.assertIn("ANKUENDIGUNGS-LUECKE", funde[0])

    def test_ankuendigung_mit_codeblock_kein_fund(self) -> None:
        text = (
            "Hier ist ein echtes Pruefwerkzeug:\n"
            "```python\nprint('x')\n```\n"
        )
        self.assertEqual(find_ankuendigungsluecken(text), [])

    def test_ohne_ankuendigung_kein_fund(self) -> None:
        text = "Irgendein Text ohne Werkzeug-Ankuendigung erzeugt keinen Hinweis."
        self.assertEqual(find_ankuendigungsluecken(text), [])


class TabellenTests(unittest.TestCase):
    def test_konsistente_zeilen_kein_fund(self) -> None:
        self.assertEqual(find_tabellen_rechenluecken(TABELLE_OK), [])

    def test_rechenfehler_wird_gefunden(self) -> None:
        funde = find_tabellen_rechenluecken(TABELLE_FEHLER)
        self.assertEqual(len(funde), 1)
        self.assertIn("RECHEN-HINWEIS", funde[0])
        self.assertIn("10.0 + (3.0) = 13.0", funde[0])

    def test_ohne_header_konvention_keine_blinde_rechnung(self) -> None:
        # Korrektur gegenueber dem Fremd-Entwurf: KEINE positionsbasierte
        # Blindpruefung beliebiger Zahlentabellen (False-Positive-Gefahr).
        self.assertEqual(find_tabellen_rechenluecken(TABELLE_OHNE_KONVENTION), [])

    def test_rundungstoleranz(self) -> None:
        # 15,09 vs 15,1: Rundungsdifferenz 0.01 liegt innerhalb der
        # Toleranz (RUNDUNG != FEHLER).
        text = (
            "| Position | Ausgang | Veraenderung | Neu |\n"
            "|---|---|---|---|\n"
            "| Posten | 15,09 | +0,01 | 15,1 |\n"
        )
        self.assertEqual(find_tabellen_rechenluecken(text), [])


class AuditTextTests(unittest.TestCase):
    def test_fail_closed_leerer_text(self) -> None:
        with self.assertRaises(ValueError):
            audit_text("   ")
        with self.assertRaises(ValueError):
            audit_text("")

    def test_kombination(self) -> None:
        text = (
            "Hier ist ein echtes Pruefskript, versprochen.\n" + TABELLE_FEHLER
        )
        ergebnis = audit_text(text)
        self.assertEqual(ergebnis["anzahl"], 2)
        self.assertEqual(ergebnis["urteil"], "HINWEISE")

    def test_pass_urteil(self) -> None:
        ergebnis = audit_text("Ein voellig unauffaelliger Text.")
        self.assertEqual(ergebnis["urteil"], "PASS")
        self.assertIn("SCAN != GARANTIE", ergebnis["grenze"])


class CliTests(unittest.TestCase):
    def test_self_check_pass(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(MODUL), "--self-check"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout + proc.stderr)
        self.assertIn("PASS", proc.stdout)

    def test_datei_fehlt_input_error(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(MODUL), "/nicht/vorhanden.md"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, EXIT_INPUT_ERROR)

    def test_findings_exit_code(self) -> None:
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
            fh.write("Hier ist ein echtes Pruefwerkzeug.\n" + TABELLE_FEHLER)
            name = fh.name
        try:
            proc = subprocess.run(
                [sys.executable, str(MODUL), name],
                capture_output=True, text=True,
            )
        finally:
            pathlib.Path(name).unlink(missing_ok=True)
        self.assertEqual(proc.returncode, EXIT_FINDINGS)
        self.assertIn("HINWEISE (2", proc.stdout)

    def test_pass_exit_code(self) -> None:
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as fh:
            fh.write("Ein Text ohne Ankuendigung und ohne Rechenluecke.")
            name = fh.name
        try:
            proc = subprocess.run(
                [sys.executable, str(MODUL), name],
                capture_output=True, text=True,
            )
        finally:
            pathlib.Path(name).unlink(missing_ok=True)
        self.assertEqual(proc.returncode, EXIT_OK)


class DokuPinTests(unittest.TestCase):
    """Doku-pinnend (Regel #547: umbruch-normalisiert)."""

    def test_doku_verortet_korrekturen(self) -> None:
        import re
        doc = (
            pathlib.Path(__file__).resolve().parents[1]
            / "docs"
            / "V91-FREMDBEITRAG-AUDIT-PRUEFER.md"
        )
        self.assertTrue(doc.exists())
        text = re.sub(r"\s+", " ", doc.read_text(encoding="utf-8"))
        self.assertIn("HINWEIS != BEWEIS", text)
        self.assertIn("SCAN != GARANTIE", text)
        self.assertIn("NICHT LAUFFAEHIG", text)
        self.assertIn("False Positives", text)
        self.assertIn("RUNDUNG != FEHLER", text)
        self.assertIn("SYNTHETISCH != MESSUNG", text)


if __name__ == "__main__":
    unittest.main()
