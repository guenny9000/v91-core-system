#!/usr/bin/env python3
"""Tests fuer controller/module_contracts.py (Issue #526).

Akzeptanzkriterien des Issues: je Domaene mindestens ein maschinen-
pruefbarer Fixture-Test fuer GUELTIG, FEHLEND, VERALTET, WIDER-
SPRUECHLICH. Alle Fixtures sind SYNTHETIC_TEST_DATA und niemals
eine reale Messung (SYNTHETISCH != MESSUNG). Taxonomie ist REUSE
aus evidence_report (BELEGT/IN ARBEIT/VORSCHLAG/NICHT GEPRUEFT/
UNKNOWN) plus NICHT VERFUEGBAR; keine zweite Status-Welt.
pytest-kompatibel und ohne pytest lauffaehig (Runner unten).
NUR eigene Erzeugung, keine Dateien (Dauerregel #525)."""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from module_contracts import (  # noqa: E402
    validiere_digital,
    validiere_kreislauf,
    validiere_modul,
    validiere_nachweisblock,
)

# SYNTHETIC_TEST_DATA: alle Fixtures sind synthetisch, keine reale Messung.
SYNTHETIC_TEST_DATA = True
HEUTE = "2026-11-28"


def _fixture(domaene: str) -> dict:
    """Gueltiger SYNTHETIC_TEST_DATA-Nachweisblock je Domaene."""
    basis = {
        "module_id": f"MOD-{domaene.upper()}-T",
        "ziel": "Autarkie foerdern, ehrlich messen",
        "systemgrenze": "V91-Testknoten SYNTHETIC",
        "messung": {"groesse": "Beispielgroesse", "einheit": "kWh",
                    "definition": "Zaehlerdifferenz", "zeitraum": "2026-11"},
        "quelle": {"referenz": "synthetic/2026-11.jsonl",
                   "zeitstempel": "2026-11-28T22:00Z",
                   "methode": "SYNTHETIC_TEST_DATA-Verfahren",
                   "rohdaten": "none", "unsicherheit": "UNKNOWN",
                   "grenzen": "keine Pauschalisierung"},
        "status": "UNKNOWN",
        "autorisierung": {"rollen": ["BETREIBER"], "auth_verified": False},
        "baseline": "UNKNOWN",
        "ergebnis": {},
        "nebenwirkungen": {"bekannt": "keine"},
        "rollback": "NOT_AVAILABLE",
        "naechste_pruefung": {"schritt": "echte Daten verbinden",
                              "rolle": "BETREIBER", "datum": "2026-12-31"},
    }
    if domaene == "energie":
        basis["ergebnis"] = {"e_gesamt_kwh": 100.0, "e_nutz_kwh": 40.0, "eta": 0.4}
    elif domaene == "digital":
        basis["ergebnis"] = {
            "fehlerquote": 0.02, "fehlerquote_nenner": 500,
            "verfuegbarkeit": 0.999, "zeitfenster": "2026-11",
        }
    elif domaene == "kreislauf":
        basis["ergebnis"] = {
            "wiederverwendungsquote": 0.5, "ausschuss": 2.0,
            "einsparungsbehauptung": "Material X halbiert",
            "verlagerungspruefung": {"geprueft": True,
                                     "ergebnis": "keine Schadensverlagerung"},
        }
    return basis


# --- Einheitlicher Nachweisblock ---

def test_block_gueltig():
    for domaene in ("energie", "digital", "kreislauf"):
        ok, befunde = validiere_modul(_fixture(domaene), domaene, heute=HEUTE)
        assert ok, f"{domaene}: {befunde}"


def test_block_fehlend():
    fixture = _fixture("energie")
    del fixture["quelle"]
    ok, befunde = validiere_modul(fixture, "energie", heute=HEUTE)
    assert not ok
    assert any("quelle" in b for b in befunde)


def test_block_belegt_ohne_referenz_verweigert():
    fixture = _fixture("digital")
    fixture["status"] = "BELEGT"
    fixture["quelle"]["referenz"] = ""
    ok, befunde = validiere_modul(fixture, "digital", heute=HEUTE)
    assert not ok
    assert any("BELEGT ohne quelle.referenz" in b for b in befunde)


def test_block_status_nicht_aus_taxonomie():
    fixture = _fixture("kreislauf")
    fixture["status"] = "SUPER-GEIL"
    ok, befunde = validiere_modul(fixture, "kreislauf", heute=HEUTE)
    assert not ok
    assert any("keine gueltige V91-Statusmeldung" in b for b in befunde)


def test_block_veraltet_ueberfaellig():
    fixture = _fixture("energie")
    fixture["naechste_pruefung"]["datum"] = "2026-01-01"
    ok, befunde = validiere_modul(fixture, "energie", heute=HEUTE)
    assert not ok
    assert any("ueberfaellig" in b for b in befunde)


def test_block_unbekannte_felder():
    fixture = _fixture("energie")
    fixture["zweitregister"] = {"egal": True}
    ok, befunde = validiere_modul(fixture, "energie", heute=HEUTE)
    assert not ok
    assert any("unbekannte Felder" in b for b in befunde)


# --- Energie ---

def test_energie_eta_widerspruechlich():
    fixture = _fixture("energie")
    fixture["ergebnis"]["eta"] = 0.9
    ok, befunde = validiere_modul(fixture, "energie", heute=HEUTE)
    assert not ok
    assert any("widerspruechlich" in b for b in befunde)


def test_energie_e_gesamt_null_fail_closed():
    fixture = _fixture("energie")
    fixture["ergebnis"] = {"e_gesamt_kwh": 0.0, "e_nutz_kwh": 1.0, "eta": 0.4}
    ok, befunde = validiere_modul(fixture, "energie", heute=HEUTE)
    assert not ok
    assert any("e_gesamt_kwh muss > 0" in b for b in befunde)


def test_energie_vergleich_ohne_gleiche_grenze():
    fixture = _fixture("energie")
    fixture["vergleich"] = {"systemgrenze": "anderer Knoten"}
    ok, befunde = validiere_modul(fixture, "energie", heute=HEUTE)
    assert not ok
    assert any("GLEICHE GRENZE" in b for b in befunde)


# --- Digital/Betrieb ---

def test_digital_fehlerquote_ohne_nenner():
    fixture = _fixture("digital")
    fixture["ergebnis"]["fehlerquote_nenner"] = 0
    ok, befunde = validiere_modul(fixture, "digital", heute=HEUTE)
    assert not ok
    assert any("Nenner" in b for b in befunde)


def test_digital_verfuegbarkeit_ohne_zeitfenster():
    fixture = _fixture("digital")
    del fixture["ergebnis"]["zeitfenster"]
    ok, befunde = validiere_modul(fixture, "digital", heute=HEUTE)
    assert not ok
    assert any("Zeitfenster" in b for b in befunde)


def test_digital_betriebsanspruch_ohne_laufzeitevidenz():
    fixture = _fixture("digital")
    fixture["ergebnis"]["betriebsanspruch"] = "DAUERBETRIEB"
    ok, befunde = validiere_modul(fixture, "digital", heute=HEUTE)
    assert not ok
    assert any("Laufzeit-Evidenz" in b for b in befunde)


def test_digital_betriebsanspruch_mit_laufzeitevidenz_ok():
    fixture = _fixture("digital")
    fixture["ergebnis"]["betriebsanspruch"] = "PRODUKTIV"
    fixture["ergebnis"]["laufzeit_belege"] = ["drill/restore-2026-11-26.jsonl"]
    ok, befunde = validiere_modul(fixture, "digital", heute=HEUTE)
    assert ok, befunde


def test_digital_recovery_ohne_protokoll():
    fixture = _fixture("digital")
    fixture["ergebnis"]["recovery_zeit_min"] = 12.5
    ok, befunde = validiere_modul(fixture, "digital", heute=HEUTE)
    assert not ok
    assert any("Protokoll-Referenz" in b for b in befunde)


# --- Ressourcen & Kreislauf ---

def test_kreislauf_quote_ausserhalb_bereich():
    fixture = _fixture("kreislauf")
    fixture["ergebnis"]["wiederverwendungsquote"] = 1.5
    ok, befunde = validiere_modul(fixture, "kreislauf", heute=HEUTE)
    assert not ok
    assert any("[0, 1]" in b for b in befunde)


def test_kreislauf_einsparung_ohne_verlagerungspruefung():
    fixture = _fixture("kreislauf")
    fixture["ergebnis"]["verlagerungspruefung"] = {"geprueft": False}
    ok, befunde = validiere_modul(fixture, "kreislauf", heute=HEUTE)
    assert not ok
    assert any("TEILGRENZE" in b for b in befunde)


def test_kreislauf_ausschuss_negativ():
    fixture = _fixture("kreislauf")
    fixture["ergebnis"]["ausschuss"] = -1.0
    ok, befunde = validiere_modul(fixture, "kreislauf", heute=HEUTE)
    assert not ok
    assert any("ausschuss muss >= 0" in b for b in befunde)


# --- Grenzen ---

def test_unbekannte_domaene_fail_closed():
    ok, befunde = validiere_modul({}, "kaffee")
    assert not ok
    assert any("domaene" in b for b in befunde)


def test_autorisierung_getrennt_erkannt():
    fixture = _fixture("energie")
    fixture["autorisierung"]["auth_verified"] = True  # ANGABE, keine Pruefung
    ok, _ = validiere_modul(fixture, "energie", heute=HEUTE)
    assert ok  # Form erteilt keine Rechte, veraendert aber kein Urteil


def _run_all():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        test()
    print("\n%d module_contracts tests passed" % len(tests))


if __name__ == "__main__":
    _run_all()
