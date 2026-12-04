#!/usr/bin/env python3
"""Tests fuer die Lade-Haertung des Interessenkonflikt-Registers
(controller/interessenkonflikt_register.py, Issue #276 Punkt 4,
SYNTHETIC_TEST_DATA).

Regel: Duplikate (gleicher akteur + quelle_url) werden beim Laden
ueber den GESAMTEN Bestand abgelehnt, nicht nur benachbart; der
CLI-Pfad --check prueft NUR LESSEND und fail-closed.
stdlib-only, KEIN Netz, KEINE Dateien ausserhalb tempfile/eigener
Erzeugung (Dauerregel PR #525).
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

REPO_WURZEL = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_WURZEL / "controller"))

import interessenkonflikt_register as ikr  # noqa: E402


def _eintrag(akteur: str, url: str) -> dict:
    return {
        "schema": ikr.SCHEMA_VERSION,
        "akteur": akteur,
        "rollen": ["amt"],
        "beschreibung": "SYNTHESE: Mandatsverzeichnis als Formalbeispiel.",
        "quelle_url": url,
        "quelle_titel": "SYNTHESEQUELLE AMTSBLATT",
        "quelle_datum": "2026-12-04",
        "pruefstatus": "NICHT_GEPRUEFT",
    }


def _schreibe_register(pfad: pathlib.Path, eintraege: list) -> None:
    daten = {"schema": ikr.SCHEMA_VERSION, "eintraege": eintraege}
    pfad.write_text(json.dumps(daten, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")


class LadenHaertungTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pfad = pathlib.Path(self._tmp.name) / "register.json"

    def test_nicht_benachbartes_duplikat_wird_abgelehnt(self):
        _schreibe_register(self.pfad, [
            _eintrag("SYNTHESE-AMT-A", "https://example.org/a"),
            _eintrag("SYNTHESE-AMT-B", "https://example.org/b"),
            _eintrag("SYNTHESE-AMT-A", "https://example.org/a"),
        ])
        with self.assertRaises(ikr.InteressenkonfliktError):
            ikr.InteressenkonfliktRegister(self.pfad)

    def test_benachbartes_duplikat_wird_abgelehnt(self):
        _schreibe_register(self.pfad, [
            _eintrag("SYNTHESE-AMT-A", "https://example.org/a"),
            _eintrag("SYNTHESE-AMT-A", "https://example.org/a"),
        ])
        with self.assertRaises(ikr.InteressenkonfliktError):
            ikr.InteressenkonfliktRegister(self.pfad)

    def test_gleiche_url_verschiedene_akteure_erlaubt(self):
        _schreibe_register(self.pfad, [
            _eintrag("SYNTHESE-AMT-A", "https://example.org/gemeinsam"),
            _eintrag("SYNTHESE-AMT-B", "https://example.org/gemeinsam"),
        ])
        register = ikr.InteressenkonfliktRegister(self.pfad)
        self.assertEqual(len(register.eintraege), 2)

    def test_roundtrip_speichern_laden_verlustfrei(self):
        register = ikr.InteressenkonfliktRegister(self.pfad)
        e1 = ikr.eintrag_eroeffnen(
            akteur="SYNTHESE-AMT-R",
            rollen=["amt"],
            beschreibung="SYNTHESE: Verzeichnis-Eintrag als Formalbeispiel.",
            quelle_url="https://example.org/r",
            quelle_titel="SYNTHESEQUELLE R",
            quelle_datum="2026-12-04",
        )
        e2 = ikr.eintrag_eroeffnen(
            akteur="SYNTHESE-AMT-R",
            rollen=["amt"],
            beschreibung="SYNTHESE: Zweite Quelle desselben Amtes.",
            quelle_url="https://example.org/r2",
            quelle_titel="SYNTHESEQUELLE R2",
            quelle_datum="2026-12-04",
        )
        register.aufnehmen(e1)
        register.aufnehmen(e2)
        register.speichern()
        neu = ikr.InteressenkonfliktRegister(self.pfad)
        self.assertEqual(neu.eintraege, [e1, e2])

    def test_fehlermeldung_nennt_duplikat(self):
        _schreibe_register(self.pfad, [
            _eintrag("SYNTHESE-AMT-A", "https://example.org/a"),
            _eintrag("SYNTHESE-AMT-B", "https://example.org/b"),
            _eintrag("SYNTHESE-AMT-A", "https://example.org/a"),
        ])
        with self.assertRaises(ikr.InteressenkonfliktError) as ctx:
            ikr.InteressenkonfliktRegister(self.pfad)
        self.assertIn("duplikat", str(ctx.exception))


class CliCheckTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.pfad = pathlib.Path(self._tmp.name) / "register.json"

    def test_check_gueltiges_register_exit_0(self):
        _schreibe_register(self.pfad, [_eintrag("SYNTHESE-AMT-C", "https://example.org/c")])
        self.assertEqual(ikr.main(["--check", str(self.pfad)]), 0)

    def test_check_duplikat_exit_1(self):
        _schreibe_register(self.pfad, [
            _eintrag("SYNTHESE-AMT-C", "https://example.org/c"),
            _eintrag("SYNTHESE-AMT-C", "https://example.org/c"),
        ])
        self.assertEqual(ikr.main(["--check", str(self.pfad)]), 1)

    def test_check_fehlende_datei_exit_1(self):
        fehlt = pathlib.Path(self._tmp.name) / "fehlt.json"
        self.assertEqual(ikr.main(["--check", str(fehlt)]), 1)

    def test_check_verfaelschtes_schema_exit_1(self):
        self.pfad.write_text(
            json.dumps({"schema": "fremd", "eintraege": []}), encoding="utf-8"
        )
        self.assertEqual(ikr.main(["--check", str(self.pfad)]), 1)


if __name__ == "__main__":
    unittest.main()
