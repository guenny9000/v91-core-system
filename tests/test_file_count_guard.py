"""
Tests fuer controller/file_count_guard.py (File-Count-Guard,
Fremdbericht-Kern "File-Count-Check", am Bestand als Luecke
nachgemessen; keine 1:1-Uebernahme des V190-Fantom-Status).

Fail-closed-Pins: ungueltige Schwellen sind FEHLER (kein stiller
Fallback); Zaehlung ignoriert Standard-Exklusionen (.git,
__pycache__, node_modules) und weist DIE VORGEFUNDENEN aus;
WARNUNG != FEHLER; GUARD != GELTUNG; WACHEN != AENDERN (der
Guard loescht und veraendert nichts). Alle Fixtures NUR in
tempfile (DAUERREGEL: nie ausserhalb eigenem Erzeugnis).
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile

CONTROLLER = pathlib.Path(__file__).resolve().parents[1] / "controller" / "file_count_guard.py"
sys.path.insert(0, str(CONTROLLER.parent))

import file_count_guard as fcg  # noqa: E402


def _fixture(basis: pathlib.Path, n_dateien: int) -> None:
    for i in range(n_dateien):
        (basis / ("f" + str(i) + ".txt")).write_text("x", encoding="utf-8")


def test_zaehlung_ohne_exklusion() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        basis = pathlib.Path(tmp)
        _fixture(basis, 5)
        anzahl, ausgeschlossen = fcg.zaehle_dateien(basis)
        assert anzahl == 5
        assert ausgeschlossen == []


def test_standard_exklusionen_werden_nicht_gezaehlt_und_ausgewiesen() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        basis = pathlib.Path(tmp)
        _fixture(basis, 3)
        (basis / ".git").mkdir()
        (basis / ".git" / "config").write_text("x", encoding="utf-8")
        (basis / "__pycache__").mkdir()
        (basis / "__pycache__" / "mod.pyc").write_text("x", encoding="utf-8")
        anzahl, ausgeschlossen = fcg.zaehle_dateien(basis)
        assert anzahl == 3
        assert ".git" in ausgeschlossen
        assert "__pycache__" in ausgeschlossen


def test_exklusionen_aufruferdefiniert() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        basis = pathlib.Path(tmp)
        _fixture(basis, 2)
        (basis / "build").mkdir()
        (basis / "build" / "a.bin").write_text("x", encoding="utf-8")
        anzahl, ausgeschlossen = fcg.zaehle_dateien(basis, frozenset({"build"}))
        assert anzahl == 2
        assert ausgeschlossen == ["build"]


def test_bewerte_stufen() -> None:
    assert fcg.bewerte(5, 10, 20) == "OK"
    assert fcg.bewerte(15, 10, 20) == "WARNUNG"
    assert fcg.bewerte(25, 10, 20) == "LIMIT_UEBERSCHRITTEN"


def test_schwellen_fail_closed() -> None:
    for bad in [(0, 10), (-1, 10), (30, 20)]:
        try:
            fcg._pruefe_schwellen(*bad)
        except fcg.FileCountGuardError:
            continue
        raise AssertionError("haette FEHLER sein muessen: " + repr(bad))
    try:
        fcg._pruefe_schwellen(True, 10)  # bool ist kein gueltiger Schwellwert
    except fcg.FileCountGuardError:
        pass
    else:
        raise AssertionError("bool haette abgelehnt werden muessen")


def test_pfad_fail_closed() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        datei = pathlib.Path(tmp) / "a.txt"
        datei.write_text("x", encoding="utf-8")
        for schlecht in [datei, pathlib.Path(tmp) / "gibt_es_nicht"]:
            try:
                fcg.zaehle_dateien(schlecht)
            except fcg.FileCountGuardError:
                continue
            raise AssertionError("haette FEHLER sein muessen: " + str(schlecht))


def test_guard_ergebnisfelder() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        basis = pathlib.Path(tmp)
        _fixture(basis, 4)
        ergebnis = fcg.guard(basis, warn=3, maximum=9)
        assert ergebnis["mechanismus"] == "file_count_guard.v1"
        assert ergebnis["datei_anzahl"] == 4
        assert ergebnis["status"] == "WARNUNG"
        assert ergebnis["warn_schwelle"] == 3
        assert ergebnis["max_schwelle"] == 9
        assert "GUARD != GELTUNG" in ergebnis["hinweis"]


def test_wachen_nicht_aendern() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        basis = pathlib.Path(tmp)
        _fixture(basis, 2)
        vorher = sorted(p.name for p in basis.iterdir())
        fcg.guard(basis, warn=1, maximum=5)
        nachher = sorted(p.name for p in basis.iterdir())
        assert vorher == nachher


def test_cli_exitcodes() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        basis = pathlib.Path(tmp)
        _fixture(basis, 2)
        laeufe = [
            ([], 0),
            (["--warn-schwelle", "1"], 1),
            (["--warn-schwelle", "1", "--max-schwelle", "1"], 2),
            (["--warn-schwelle", "0"], 3),
        ]
        for extra, erwartet in laeufe:
            fertig = subprocess.run(
                [sys.executable, str(CONTROLLER), "--pfad", str(basis)] + extra,
                capture_output=True, text=True,
            )
            assert fertig.returncode == erwartet, (extra, fertig.returncode, fertig.stdout)


def test_cli_self_check_bestandsfaehig() -> None:
    fertig = subprocess.run(
        [sys.executable, str(CONTROLLER), "--self-check"],
        capture_output=True, text=True,
    )
    assert fertig.returncode == 0, fertig.stdout
    daten = json.loads(fertig.stdout)
    assert daten["self_check"] == "PASS"
    assert daten["repo_bestand"] == "NICHT_GEPRUEFT"


def test_header_und_ascii_disziplin() -> None:
    roh = CONTROLLER.read_bytes()
    assert roh.startswith(b"#!/usr/bin/env python3")
    text = roh.decode("utf-8")
    for pflicht in [
        "V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)",
        "Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.",
        "GUARD != GELTUNG",
        "WACHEN != AENDERN",
        "WARNUNG != EINGRIFF",
    ]:
        assert pflicht in text, pflicht
