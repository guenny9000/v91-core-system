#!/usr/bin/env python3
"""Tests fuer controller/markdown_audit.py (Fremdbericht-Audit).

Ursprung: Betreiber-Relay eines Fremd-Entwurfs (28.11.2026), am
Bestand nachgemessen. Diese Tests sichern: (a) der Ankundigungs-
Check schlaegt bei behauptetem Code ohne Codeblock an, (b) generische
Woerter allein loesen KEINEN falschen Befund aus (Entwurfs-Schwaeche
beseitigt), (c) der Zeilen-Rechencheck rechnet echt nach, (d) der
Spaltensummen-Check (Summenzeile vs. Summe der Werte) Sebastians
Beiselfall abbildet: 5+4+3+2 = 14,0, angegeben 15,1 => Befund,
(e) nicht-numerische Spalten bleiben NICHT GEPRUEFT (kein Befund,
kein PASS), (f) Toleranz fail-closed, (g) CLI-Exitcodes 0/1/2.
pytest-kompatibel und ohne pytest lauffaehig (Runner unten).
Tests nutzen NUR tempfile/eigene Erzeugung (Dauerregel #525).
"""

from __future__ import annotations

import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from markdown_audit import (  # noqa: E402
    audit_text,
    main,
    parse_german_number,
)


def test_german_number_formats():
    assert parse_german_number("150,9") == 150.9
    assert parse_german_number("1.234,56") == 1234.56
    assert parse_german_number("15") == 15.0
    assert parse_german_number("15 Mrd. EUR") == 15.0
    assert parse_german_number("abc") is None
    assert parse_german_number("-5") == -5.0
    assert parse_german_number("") is None


def test_announce_without_codeblock_is_finding():
    text = "Hier ist ein echtes Pruefskript, direkt ausfuehrbar."
    findings = audit_text(text)
    assert len(findings) == 1
    assert findings[0]["rule"] == "CODE_ANGEKUENDIGT_OHNE_BLOCK"


def test_announce_with_codeblock_is_clean():
    text = "Hier ist ein echtes Pruefskript:\n```\nprint('x')\n```"
    findings = audit_text(text)
    assert findings == []


def test_generic_words_do_not_trigger_finding():
    # Entwurfs-Schwaeche: generische Woerter allein => KEIN Befund.
    text = (
        "Wir stellen Ressourcen bereit, um Werkzeuge zu kaufen. "
        "Das Team kuemmert sich um den Rest. Im Alltag ist das Skript "
        "gemeint, aber niemand kuendigt hier etwas an."
    )
    findings = audit_text(text)
    assert findings == []


def test_row_rechenfehler_detected():
    text = (
        "| Posten | Ausgang | Delta | Neu |\n"
        "|---|---|---|---|\n"
        "| Kita | 150,9 | 2,0 | 152,9 |\n"
        "| Strasse | 150,9 | 2,0 | 153,0 |\n"
    )
    findings = audit_text(text)
    assert any(f["rule"] == "ZEILEN_RECHENFEHLER" for f in findings)


def test_row_rechenfehler_clean_when_consistent():
    text = (
        "| Posten | Ausgang | Delta | Neu |\n"
        "|---|---|---|---|\n"
        "| Kita | 150,9 | 2,0 | 152,9 |\n"
    )
    assert audit_text(text) == []


def test_row_with_non_numeric_cells_is_unchecked():
    text = (
        "| Posten | Ausgang | Delta | Neu |\n"
        "|---|---|---|---|\n"
        "| Kita | offen | 2,0 | 152,9 |\n"
    )
    assert audit_text(text) == []


def test_summenzeile_falsch_detected_betreiber_beispielfall():
    # Betreiber-Beispielfall: 5 + 4 + 3 + 2 = 14,0, angegeben 15,1.
    text = (
        "| Bereich | Betrag (Mrd. EUR) |\n"
        "|---|---|\n"
        "| Gesundheit | 5,0 |\n"
        "| Bildung | 4,0 |\n"
        "| Verwaltung | 3,0 |\n"
        "| Infrastruktur | 2,0 |\n"
        "| Gesamt | 15,1 |\n"
    )
    findings = audit_text(text)
    summen = [f for f in findings if f["rule"] == "SUMMENZEILE_ABWICHUNG"]
    assert len(summen) == 1
    assert "14.0" in summen[0]["detail"] and "15.1" in summen[0]["detail"]


def test_summenzeile_korrekt_is_clean():
    text = (
        "| Bereich | Betrag |\n"
        "|---|---|\n"
        "| A | 5,0 |\n"
        "| B | 4,0 |\n"
        "| Gesamt | 9,0 |\n"
    )
    assert audit_text(text) == []


def test_summenzeile_unklar_is_unchecked_not_pass():
    # Nicht-numerische Datenzelle => Spalte NICHT GEPRUEFT, kein Befund.
    text = (
        "| Bereich | Betrag |\n"
        "|---|---|\n"
        "| A | 5,0 |\n"
        "| B | offen |\n"
        "| Gesamt | 9,0 |\n"
    )
    assert audit_text(text) == []


def test_summenzeile_nicht_als_rechenzeile():
    # Summenzeile darf KEINEN ZEILEN_RECHENFEHLER ausloesen.
    text = (
        "| Posten | Ausgang | Delta | Neu |\n"
        "|---|---|---|---|\n"
        "| Kita | 10,0 | 2,0 | 12,0 |\n"
        "| Summe | 30,0 | 6,0 | 36,0 |\n"
    )
    findings = audit_text(text)
    assert not any(f["rule"] == "ZEILEN_RECHENFEHLER" for f in findings)


def test_negativ_toleranz_raises():
    try:
        audit_text("x", toleranz=-0.1)
        raise AssertionError("ValueError erwartet (fail-closed)")
    except ValueError:
        pass


def test_cli_exit_codes():
    with tempfile.NamedTemporaryFile(
        "w", suffix=".md", delete=False, encoding="utf-8"
    ) as handle:
        handle.write("Sauberer Text ohne Behauptungsluecken.")
        path = handle.name
    assert main([path]) == 0
    os.unlink(path)

    with tempfile.NamedTemporaryFile(
        "w", suffix=".md", delete=False, encoding="utf-8"
    ) as handle:
        handle.write("Hier ist ein echtes Werkzeug fuer alles.")
        bad = handle.name
    assert main([bad]) == 1
    os.unlink(bad)

    assert main(["/dieser/pfad/existiert/nicht.md"]) == 2
    assert main(["/dieser/pfad/existiert/nicht.md", "--toleranz", "-1"]) == 2


def _run_all():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
    print("\n%d markdown_audit tests passed" % len(tests))


if __name__ == "__main__":
    _run_all()
