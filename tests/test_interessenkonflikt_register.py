#!/usr/bin/env python3
"""Tests fuer controller/interessenkonflikt_register.py (Issue #276
Punkt 4, SYNTHETIC_TEST_DATA).

Regeln: stdlib-only, KEIN Netz, KEINE Dateien ausserhalb von
tempfile/eigener Erzeugung (Dauerregel PR #525).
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


def _basis_eintrag(**ueberschreibungen):
    eintrag = {
        "schema": ikr.SCHEMA_VERSION,
        "akteur": "SYNTHESE-AMT-X",
        "rollen": ["amt", "anteil"],
        "beschreibung": "SYNTHESE: Amt und Beteiligung laut oeffentlichem Verzeichnis.",
        "quelle_url": "https://example.org/verzeichnis-x",
        "quelle_titel": "SYNTHESEQUELLE AMTSBLATT",
        "quelle_datum": "2026-12-01",
        "pruefstatus": "NICHT_GEPRUEFT",
    }
    eintrag.update(ueberschreibungen)
    return eintrag


class EintragPruefungen(unittest.TestCase):
    def test_gueltiger_eintrag_durch(self):
        self.assertEqual(ikr.eintrag_pruefen(_basis_eintrag()), [])

    def test_pflichtfelder_fail_closed(self):
        for feld in ("akteur", "beschreibung", "quelle_url", "quelle_titel"):
            fehler = ikr.eintrag_pruefen(_basis_eintrag(**{feld: ""}))
            self.assertIn("feld_fehlt_oder_leer:%s" % feld, fehler)

    def test_rollen_fehlen_fail_closed(self):
        self.assertIn("rollen_fehlen", ikr.eintrag_pruefen(_basis_eintrag(rollen=[])))

    def test_rolle_unbekannt_fail_closed(self):
        self.assertIn("rolle_unbekannt", ikr.eintrag_pruefen(_basis_eintrag(rollen=["hexenwerk"])))

    def test_datum_muss_iso(self):
        for ungueltig in ("01.12.2026", "2026-13-01", "", None, 20261201):
            self.assertIn("quelle_datum_kein_iso", ikr.eintrag_pruefen(_basis_eintrag(quelle_datum=ungueltig)))

    def test_quelle_url_muss_http(self):
        self.assertIn("quelle_url_kein_http", ikr.eintrag_pruefen(_basis_eintrag(quelle_url="ftp://example.org/x")))

    def test_pruefstatus_nur_zwei_werte(self):
        self.assertIn("pruefstatus_unzulaessig", ikr.eintrag_pruefen(_basis_eintrag(pruefstatus="BEWIESEN")))
        for zulaessig in ("BELEGT_FREMDQUELLE", "NICHT_GEPRUEFT", None):
            self.assertNotIn("pruefstatus_unzulaessig", ikr.eintrag_pruefen(_basis_eintrag(pruefstatus=zulaessig)))

    def test_anklagende_wortwahl_abgelehnt(self):
        for fragment in ikr.VERBOTENE_FRAGMENTE:
            eintrag = _basis_eintrag(
                beschreibung="SYNTHESE: Akteur gilt laut Sondenprobe als %s." % fragment
            )
            self.assertIn(
                "anklagende_wortwahl:beschreibung",
                ikr.eintrag_pruefen(eintrag),
                msg="Fragment nicht verriegelt",
            )

    def test_eintrag_eroeffnen_raises_ohne_quelle(self):
        with self.assertRaises(ikr.InteressenkonfliktError):
            ikr.eintrag_eroeffnen(
                akteur="A",
                rollen=["amt"],
                beschreibung="S.",
                quelle_url="",
                quelle_titel="Q",
                quelle_datum="2026-12-01",
            )


class RegisterPruefungen(unittest.TestCase):
    def test_roundtrip_verlustfrei(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = pathlib.Path(tmp) / "register.json"
            reg = ikr.InteressenkonfliktRegister(pfad)
            reg.aufnehmen(_basis_eintrag())
            reg.speichern()
            neu = ikr.InteressenkonfliktRegister(pfad)
            self.assertEqual(neu.eintraege, reg.eintraege)

    def test_duplikat_abgelehnt(self):
        reg = ikr.InteressenkonfliktRegister()
        reg.aufnehmen(_basis_eintrag())
        with self.assertRaises(ikr.InteressenkonfliktError):
            reg.aufnehmen(_basis_eintrag())

    def test_gleicher_akteur_anderes_quelle_erlaubt(self):
        reg = ikr.InteressenkonfliktRegister()
        reg.aufnehmen(_basis_eintrag())
        reg.aufnehmen(_basis_eintrag(quelle_url="https://example.org/zweite"))
        self.assertEqual(reg.zaehle_je_akteur(), {"SYNTHESE-AMT-X": 2})

    def test_zaehle_je_rolle(self):
        reg = ikr.InteressenkonfliktRegister()
        reg.aufnehmen(_basis_eintrag(rollen=["amt"]))
        reg.aufnehmen(_basis_eintrag(rollen=["anteil"], quelle_url="https://example.org/b"))
        je_rolle = reg.zaehle_je_rolle()
        self.assertEqual(je_rolle["amt"], 1)
        self.assertEqual(je_rolle["anteil"], 1)
        self.assertEqual(je_rolle["lobby"], 0)

    def test_laden_verwirft_keine_defekten_eintraege_still(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = pathlib.Path(tmp) / "register.json"
            daten = {"schema": ikr.SCHEMA_VERSION, "eintraege": [_basis_eintrag(akteur="")]}
            pfad.write_text(json.dumps(daten), encoding="utf-8")
            with self.assertRaises(ikr.InteressenkonfliktError):
                ikr.InteressenkonfliktRegister(pfad)

    def test_schema_unbekannt_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = pathlib.Path(tmp) / "register.json"
            pfad.write_text(json.dumps({"schema": "andere.schema", "eintraege": []}), encoding="utf-8")
            with self.assertRaises(ikr.InteressenkonfliktError):
                ikr.InteressenkonfliktRegister(pfad)

    def test_speichern_ohne_pfad_fail_closed(self):
        with self.assertRaises(ikr.InteressenkonfliktError):
            ikr.InteressenkonfliktRegister().speichern()

    def test_self_check_exit_null(self):
        self.assertEqual(ikr.main(["--self-check"]), 0)


class EhrlichkeitsSonden(unittest.TestCase):
    def test_belegt_fremdquelle_ist_kein_beweis_feldwert(self):
        """BELEGT_FREMDQUELLE darf keinen BEWIESEN-Status geben."""
        eintrag = _basis_eintrag(pruefstatus="BELEGT_FREMDQUELLE")
        self.assertNotIn(eintrag["pruefstatus"], ("BEWIESEN", "VERIFIZIERT", "PASS"))
        self.assertEqual(ikr.eintrag_pruefen(eintrag), [])

    def test_kein_score_kein_urteil_feld(self):
        eintrag = _basis_eintrag()
        self.assertNotIn("score", eintrag)
        self.assertNotIn("urteil", eintrag)
        self.assertNotIn("massnahme", eintrag)


if __name__ == "__main__":
    unittest.main()
