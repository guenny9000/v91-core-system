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


# --- ZUSATZ 28.11.2026: UNBELEGTE_ZAHL, UMSCHICHTUNGSSUMME, --check-dir ---

UMSCHICHTUNGSTABELLE = (
    "| Bereich | Ausgang | Veraenderung | Neu |\n"
    "|---|---|---|---|\n"
    "| Ruestung | 150,9 | -15,1 | 135,8 |\n"
    "| Bildung | 50 | 5 | 55 |\n"
    "| Gesundheit | 40 | 4 | 44 |\n"
    "| Klimafonds | 30 | 3 | 33 |\n"
    "| Verkehr | 20 | 2 | 22 |\n"
)


def test_unbelegte_zahl_ohne_kontext():
    text = "Der Posten umfasst 150,9 Mrd. € und soll sinken."
    findings = audit_text(text)
    assert len(findings) == 1
    assert findings[0]["rule"] == "UNBELEGTE_ZAHL"


def test_belegte_zahl_mit_kontext_kein_befund():
    text = ("Im Bundeshaushalt 2025 sind fuer den Posten 150,9 Mrd. € "
            "angegeben (Quelle: SIPRI-Bericht).")
    findings = audit_text(text)
    assert findings == []


def test_unbelegte_zahl_in_tabellenzeile_ohne_quellenspalte():
    text = ("| Bereich | Betrag |\n|---|---|\n| Posten A | 150,9 Mrd. € |\n")
    findings = audit_text(text)
    assert [f["rule"] for f in findings] == ["UNBELEGTE_ZAHL"]


def test_tabellenkopf_als_quellenkontext():
    text = ("| Bereich | 2024 | Quelle |\n|---|---|---|\n"
            "| Posten A | 150,9 Mrd. € | SIPRI |\n")
    findings = audit_text(text)
    assert findings == []


def test_umschichtungssumme_beiselfall_150_9():
    findings = audit_text(UMSCHICHTUNGSTABELLE)
    rules = [f["rule"] for f in findings]
    assert "UMSCHICHTUNGSSUMME" in rules
    befund = [f for f in findings if f["rule"] == "UMSCHICHTUNGSSUMME"][0]
    assert "-1.1" in befund["detail"] or "-1,1" in befund["detail"]


def test_wachstumstabelle_kein_umschichtungsbefund():
    text = ("| Bereich | Ausgang | Veraenderung | Neu |\n"
            "|---|---|---|---|\n"
            "| A | 10 | 2 | 12 |\n"
            "| B | 20 | 3 | 23 |\n"
            "| C | 30 | 4 | 34 |\n")
    findings = audit_text(text)
    assert all(f["rule"] != "UMSCHICHTUNGSSUMME" for f in findings)


def test_umschichtung_aufgehend_kein_befund():
    text = ("| Bereich | Ausgang | Veraenderung | Neu |\n"
            "|---|---|---|---|\n"
            "| A | 100 | -15,1 | 84,9 |\n"
            "| B | 50 | 5 | 55 |\n"
            "| C | 40 | 4 | 44 |\n"
            "| D | 30 | 3 | 33 |\n"
            "| E | 20 | 3,1 | 23,1 |\n")
    findings = audit_text(text)
    assert all(f["rule"] != "UMSCHICHTUNGSSUMME" for f in findings)


def test_check_dir_cli_exitcodes():
    import pathlib
    with tempfile.TemporaryDirectory() as tmp:
        ordner = pathlib.Path(tmp) / "outputs"
        (ordner / "sub").mkdir(parents=True)
        (ordner / "gut.md").write_text(
            "Im Haushalt 2025 sind 150,9 Mrd. € (Quelle: SIPRI).",
            encoding="utf-8",
        )
        (ordner / "sub" / "schlecht.md").write_text(
            "Hier ist ein echtes Werkzeug fuer alles.",
            encoding="utf-8",
        )
        assert main(["--check-dir", str(ordner)]) == 1

    with tempfile.TemporaryDirectory() as tmp:
        pathlib.Path(tmp).joinpath("leer.txt").write_text("x", encoding="utf-8")
        assert main(["--check-dir", tmp]) == 2

    assert main(["--check-dir", "/dieser/pfad/existiert/nicht"]) == 2
    assert main(["/irgendwas.md", "--check-dir", "/tmp"]) == 2
    assert main([]) == 2


# --- ZUSATZ 28.11.2026 (Runde 3): Escape-Pipes, UNKNOWN != PASS ---

def test_escapte_pipe_rechenfehler_wird_gefunden():
    # Ohne Escape-Split verschleierte ein falscher Zellen-Split
    # diesen Rechenfehler; mit _split_row_cells bleibt
    # "Ruestung | Marine" EINE Zelle und die Zeile wird gerechnet.
    text = ("| Bereich | Ausgang | Veraenderung | Neu |\n"
            "|---|---|---|---|\n"
            "| Ruestung \\| Marine | 100 | -10 | 80 |\n")
    findings = audit_text(text)
    rules = [f["rule"] for f in findings]
    assert "ZEILEN_RECHENFEHLER" in rules


def test_escapte_pipe_korrekte_zeile_kein_befund():
    text = ("| Bereich | Ausgang | Veraenderung | Neu |\n"
            "|---|---|---|---|\n"
            "| Ruestung \\| Marine | 100 | -10 | 90 |\n")
    findings = audit_text(text)
    assert findings == []


def test_pass_zeile_nennt_unknown():
    import contextlib
    import io
    with tempfile.NamedTemporaryFile(
        "w", suffix=".md", delete=False, encoding="utf-8"
    ) as handle:
        handle.write("Vollkommen unauffaelliger Satz ohne alles.")
        path = handle.name
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        assert main([path]) == 0
    os.unlink(path)
    normalisiert = " ".join(buf.getvalue().split())
    assert "UNKNOWN != PASS" in normalisiert
    assert "PASS != BELEG" in normalisiert


def test_check_dir_pass_nennt_unknown():
    import contextlib
    import io
    import pathlib
    with tempfile.TemporaryDirectory() as tmp:
        pathlib.Path(tmp).joinpath("ok.md").write_text(
            "Vollkommen unauffaelliger Satz.", encoding="utf-8")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            assert main(["--check-dir", tmp]) == 0
    normalisiert = " ".join(buf.getvalue().split())
    assert "UNKNOWN != PASS" in normalisiert


# --- ZUSATZ 28.11.2026 (Runde 4): Negations-Guard ---

def test_negations_disclaimer_kein_befund():
    # Beiselfall: REGIONAL-RESILIENCE-MONITOR.md Zeile 3, False
    # Positive des eigenen Werkzeugs im #641-Lauf (check-dir).
    text = ("Status dieses Dokuments: [DESIGN] - Architektur und "
            "Messregeln definiert. Nichts hier ist [IMPLEMENTIERT], "
            "[VERIFIZIERT] oder [PRODUKTIV], solange kein Code, keine "
            "Messdaten und keine verantwortlichen Stellen existieren.")
    assert audit_text(text) == []


def test_negation_kein_code_verneint_nicht_ankuendigung():
    text = ("Kein Code, kein Skript, kein Werkzeug: dieser Absatz "
            "beschreibt nur eine Idee (im folgenden Design).")
    assert audit_text(text) == []


def test_ankuendigung_ohne_negation_bleibt_befund_mit_zeile():
    text = ("Erster Satz.\nHier ist ein echtes Pruefskript, "
            "direkt ausfuehrbar.\nDritter Satz.")
    findings = audit_text(text)
    assert len(findings) == 1
    assert findings[0]["rule"] == "CODE_ANGEKUENDIGT_OHNE_BLOCK"
    assert "Zeile 2" in findings[0]["detail"]


def test_negation_schuetzt_nur_die_eigene_zeile():
    # Echte Ankuendigung in einer anderen Zeile bleibt ein Befund,
    # auch wenn eine Nachbarzeile verneint.
    text = ("Solange kein Code existiert, bleibt alles Design.\n"
            "Hier ist ein echtes Werkzeug fuer alles.")
    findings = audit_text(text)
    assert len(findings) == 1
    assert findings[0]["rule"] == "CODE_ANGEKUENDIGT_OHNE_BLOCK"


def _run_all():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
    print("\n%d markdown_audit tests passed" % len(tests))


if __name__ == "__main__":
    _run_all()
