"""Tests fuer das Legacy-Lifecycle-Gate (Issue #276, Faehigkeit 2).

Self-contained: keine Netz-, keine Runner-Dateien, nur Tempdateien aus
eigener Erzeugung (Dauerregel aus Abschluss 26).
"""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "controller"))

from legacy_lifecycle_gate import (  # noqa: E402
    AntragFehler,
    pruefe_antrag,
    pruefe_antraege,
)

VOLL_NACHWEISE = {
    "owner": {"evidenz_status": "BELEGT", "quelle": "ticket-42"},
    "abhaengigkeits_karte": {"evidenz_status": "BELEGT"},
    "risiko_bewertung": {"evidenz_status": "BELEGT"},
    "migrationsplan": {"evidenz_status": "BELEGT"},
    "rollback_plan": {"evidenz_status": "BELEGT"},
    "continuity_check": {"evidenz_status": "BELEGT"},
}


def _antrag(**ueberschreibungen):
    basis = {
        "id": "comp-1",
        "kategorie": "SOFTWARE",
        "evidenz_status": "BELEGT",
        "notfall_oder_gesundheit": False,
        "abhaengigkeiten_aktiv": True,
        "aktion": "ISOLATE",
    }
    basis.update(VOLL_NACHWEISE)
    basis.update(ueberschreibungen)
    return basis


class SchutztregelKritischeDienste(unittest.TestCase):
    def test_notfalldienst_retire_wird_verweigert(self):
        r = pruefe_antrag(
            _antrag(kategorie="DIENST", notfall_oder_gesundheit=True, aktion="RETIRE")
        )
        self.assertEqual(r["entscheidung"], "VERWEIGERT")
        self.assertEqual(r["begruendung"], "NOTFALL_ODER_GESUNDHEIT_RETIRE_VERWEIGERT")

    def test_notfalldienst_replace_ist_nicht_verweigert(self):
        r = pruefe_antrag(
            _antrag(kategorie="DIENST", notfall_oder_gesundheit=True, aktion="REPLACE")
        )
        self.assertEqual(r["entscheidung"], "GENEHMIGUNGSFAEHIG")

    def test_nicht_boolean_notfall_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antrag(_antrag(notfall_oder_gesundheit="ja"))


class NachweisDisziplin(unittest.TestCase):
    def test_alle_nachweise_belegt_genehmigungsfaehig(self):
        r = pruefe_antrag(_antrag())
        self.assertEqual(r["entscheidung"], "GENEHMIGUNGSFAEHIG")
        self.assertEqual(r["fehlende_nachweise"], [])

    def test_ein_nachweis_unbelegt_bleibt_nicht_geprueft(self):
        antrag = _antrag()
        antrag["rollback_plan"] = {"evidenz_status": "UNBELEGT"}
        r = pruefe_antrag(antrag)
        self.assertEqual(r["entscheidung"], "NICHT_GEPRUEFT")
        self.assertEqual(r["fehlende_nachweise"], ["rollback_plan"])

    def test_continuity_check_fehlt_bleibt_nicht_geprueft(self):
        antrag = _antrag()
        del antrag["continuity_check"]
        r = pruefe_antrag(antrag)
        self.assertEqual(r["entscheidung"], "NICHT_GEPRUEFT")
        self.assertIn("continuity_check", r["fehlende_nachweise"])

    def test_unbelegte_evidenz_wird_nie_durchgelassen(self):
        r = pruefe_antrag(_antrag(evidenz_status="UNBELEGT"))
        self.assertEqual(r["entscheidung"], "NICHT_GEPRUEFT")
        self.assertIn("evidenz_status", r["fehlende_nachweise"])

    def test_nachweis_ohne_objekt_fail_closed(self):
        antrag = _antrag()
        antrag["owner"] = "BELEGT"
        with self.assertRaises(AntragFehler):
            pruefe_antrag(antrag)


class RetireZusatzregel(unittest.TestCase):
    def test_retire_mit_aktiven_abhaengigkeiten_bleibt_nicht_geprueft(self):
        r = pruefe_antrag(_antrag(aktion="RETIRE", abhaengigkeiten_aktiv=True))
        self.assertEqual(r["entscheidung"], "NICHT_GEPRUEFT")
        self.assertEqual(r["begruendung"], "RETIRE_NUR_BEI_BELEGT_INAKTIVEN_ABHAENGIGKEITEN")

    def test_retire_ohne_abhaengigkeitsangabe_bleibt_nicht_geprueft(self):
        antrag = _antrag(aktion="RETIRE")
        del antrag["abhaengigkeiten_aktiv"]
        r = pruefe_antrag(antrag)
        self.assertEqual(r["entscheidung"], "NICHT_GEPRUEFT")

    def test_retire_mit_belegt_inaktiven_abhaengigkeiten_genehmigungsfaehig(self):
        r = pruefe_antrag(_antrag(aktion="RETIRE", abhaengigkeiten_aktiv=False))
        self.assertEqual(r["entscheidung"], "GENEHMIGUNGSFAEHIG")


class ReuseKlassifikation(unittest.TestCase):
    def test_inventar_lebenszyklus_wird_uebernommen(self):
        r = pruefe_antrag(_antrag())
        self.assertIn(r["inventar_lebenszyklus"], {"SUPPORTED", "REPLACE", "ISOLATE", "RETIRE", "NICHT_GEPRUEFT"})

    def test_grenzen_nennen_autorisierung(self):
        r = pruefe_antrag(_antrag())
        joined = " ".join(r["grenzen"])
        self.assertIn("AUTORISIERUNG != DURCHFUEHRUNG", joined)


class FailClosedEingaben(unittest.TestCase):
    def test_unbekannte_aktion_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antrag(_antrag(aktion="LOESCHEN"))

    def test_unbekanntes_feld_fail_closed(self):
        antrag = _antrag()
        antrag["geheim_zusatzfeld"] = 1
        with self.assertRaises(AntragFehler):
            pruefe_antrag(antrag)

    def test_leere_liste_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antraege([])

    def test_keine_liste_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antraege({"id": "x"})


class SammelpruefungUndCLI(unittest.TestCase):
    def test_zaehler_zaehlt_alle_drei_entscheidungen(self):
        r = pruefe_antraege(
            [
                _antrag(id="a"),
                _antrag(id="b", aktion="RETIRE", notfall_oder_gesundheit=True),
                _antrag(id="c", evidenz_status="UNBELEGT"),
            ]
        )
        self.assertEqual(r["n_antraege"], 3)
        self.assertEqual(r["entscheidungs_zaehler"]["GENEHMIGUNGSFAEHIG"], 1)
        self.assertEqual(r["entscheidungs_zaehler"]["VERWEIGERT"], 1)
        self.assertEqual(r["entscheidungs_zaehler"]["NICHT_GEPRUEFT"], 1)

    def test_self_check_liefert_getestet(self):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO / "controller") + os.pathsep + env.get("PYTHONPATH", "")
        prozess = subprocess.run(
            [sys.executable, "-m", "legacy_lifecycle_gate", "--self-check"],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        self.assertEqual(prozess.returncode, 0)
        ergebnis = json.loads(prozess.stdout)
        self.assertEqual(ergebnis["mechanismus"], "getestet")
        self.assertEqual(ergebnis["reale_antraege"], "NICHT_GEPRUEFT")

    def test_cli_ohne_argumente_exit_1(self):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO / "controller") + os.pathsep + env.get("PYTHONPATH", "")
        prozess = subprocess.run(
            [sys.executable, "-m", "legacy_lifecycle_gate"],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        self.assertEqual(prozess.returncode, 1)

    def test_cli_mit_datei_liefert_ergebnis(self):
        with tempfile.TemporaryDirectory() as tmp:
            pfad = pathlib.Path(tmp) / "antraege.json"
            pfad.write_text(json.dumps([_antrag(id="datei-1")]), encoding="utf-8")
            env = dict(os.environ)
            env["PYTHONPATH"] = str(REPO / "controller") + os.pathsep + env.get("PYTHONPATH", "")
            prozess = subprocess.run(
                [sys.executable, "-m", "legacy_lifecycle_gate", "--antraege", str(pfad)],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(prozess.returncode, 0, prozess.stderr)
            ergebnis = json.loads(prozess.stdout)
            self.assertEqual(ergebnis["ergebnisse"][0]["entscheidung"], "GENEHMIGUNGSFAEHIG")


if __name__ == "__main__":
    unittest.main()
