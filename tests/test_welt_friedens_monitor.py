"""
Tests fuer controller/welt_friedens_monitor.py und
docs/V91-WELT-FRIEDENS-MONITOR.md (pinnend).
Verriegelt: zwei GETRENNTE read-only Funktionen, REUSE
daily_report._entry_ok, GRUEN nur mit BELEGT (CLAIM != EVIDENCE),
UNKNOWN statt Raten, fail-closed, kein Netz, kein Betrieb,
MONITOR != EINGRIFF, DETECTION != AUTHORIZATION.
"""
from __future__ import annotations

import json
import re
import pathlib
import subprocess
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from controller import welt_friedens_monitor as wfm

DOC = REPO_ROOT / "docs" / "V91-WELT-FRIEDENS-MONITOR.md"
MODUL = REPO_ROOT / "controller" / "welt_friedens_monitor.py"


def _meldung(**overrides):
    basis = {
        "kategorie": "NATURGEWINN",
        "quelle": "example.org/bericht",
        "ereignis_datum": "2026-12-01",
        "veroeffentlichungs_datum": "2026-12-01",
        "sachverhalt": "Wildtierkorridor eroeffnet",
        "pruefstatus": "BELEGT",
        "stufe": "GRUEN",
    }
    basis.update(overrides)
    return basis


class KernTest(unittest.TestCase):
    def test_gueltige_weltmeldung_gruen(self):
        lage = wfm.wertet_weltmonitor([_meldung()])
        self.assertEqual(lage["gueltige_meldungen"], 1)
        self.assertEqual(lage["stufen"]["GRUEN"], 1)
        self.assertEqual(lage["gesamt_tendenz"], "BESSER")

    def test_leer_ist_unknown(self):
        lage = wfm.wertet_weltmonitor([])
        self.assertEqual(lage["gesamt_tendenz"], "UNKNOWN")
        self.assertEqual(lage["gueltige_meldungen"], 0)

    def test_gemischt_statt_drop(self):
        meldungen = [
            _meldung(),
            _meldung(kategorie="BAD_NEWS", stufe="ROT", pruefstatus="NEGATIV_BEFUND"),
        ]
        lage = wfm.wertet_weltmonitor(meldungen)
        self.assertEqual(lage["gesamt_tendenz"], "GEMISCHT")
        self.assertEqual(lage["stufen"]["ROT"], 1)

    def test_gruen_ohne_belegt_ist_verstoss(self):
        lage = wfm.wertet_weltmonitor([_meldung(pruefstatus="NICHT_GEPRUEFT")])
        self.assertEqual(lage["gueltige_meldungen"], 0)
        self.assertEqual(len(lage["verstoesse"]), 1)

    def test_falsche_kategorie_abgelehnt(self):
        lage = wfm.wertet_weltmonitor([_meldung(kategorie="KONFLIKT")])
        self.assertEqual(lage["verstoesse"][0]["fehler"][0],
                         "kategorie 'KONFLIKT' nicht in "
                         "NATURGEWINN/RESSOURCENGEWINN/MENSCHHEITSGEWINN/BAD_NEWS")

    def test_friedenskategorien_getrennt(self):
        meldungen = [
            _meldung(kategorie="DEESKALATION", stufe="GELB", pruefstatus="NICHT_GEPRUEFT"),
            _meldung(kategorie="KONFLIKT", stufe="ROT", pruefstatus="NEGATIV_BEFUND"),
        ]
        lage = wfm.wertet_friedensmonitor(meldungen)
        self.assertEqual(lage["kategorien"]["DEESKALATION"], 1)
        self.assertEqual(lage["kategorien"]["KONFLIKT"], 1)
        self.assertEqual(lage["gesamt_tendenz"], "SCHLECHTER")
        kreuz = wfm.wertet_friedensmonitor([_meldung(kategorie="NATURGEWINN")])
        self.assertEqual(len(kreuz["verstoesse"]), 1)

    def test_ereignis_nach_veroeffentlichung_ist_verstoss(self):
        lage = wfm.wertet_weltmonitor([_meldung(ereignis_datum="2026-12-02")])
        self.assertEqual(lage["gueltige_meldungen"], 0)

    def test_malformed_datum_und_kein_objekt(self):
        lage = wfm.wertet_weltmonitor([_meldung(ereignis_datum="01.12.2026")])
        self.assertEqual(lage["gueltige_meldungen"], 0)
        lage2 = wfm.wertet_weltmonitor(["kein objekt"])
        self.assertEqual(lage2["verstoesse"][0]["fehler"], ["meldung ist kein Objekt"])

    def test_wurzel_fail_closed(self):
        with self.assertRaises(wfm.MonitorInputError):
            wfm.wertet_weltmonitor("keine liste")

    def test_max_best_auswertung(self):
        welt = wfm.wertet_weltmonitor([
            _meldung(),
            _meldung(kategorie="BAD_NEWS", stufe="ROT", pruefstatus="NEGATIV_BEFUND"),
        ])
        frieden = wfm.wertet_friedensmonitor([
            _meldung(kategorie="DEESKALATION", stufe="GELB", pruefstatus="NICHT_GEPRUEFT"),
        ])
        auswertung = wfm.max_best_auswertung(welt, frieden)
        self.assertEqual(auswertung["uebernehmbar_gruen_belegt"], 1)
        self.assertEqual(auswertung["handlungsbedarf_rot"], 1)
        self.assertEqual(auswertung["zu_pruefen_gelb_blau"], 1)
        self.assertEqual(auswertung["gesamturteil"], "GEMISCHT")

    def test_max_best_auswertung_unknown(self):
        leer = wfm.wertet_weltmonitor([])
        frieden = wfm.wertet_friedensmonitor([])
        auswertung = wfm.max_best_auswertung(leer, frieden)
        self.assertEqual(auswertung["gesamturteil"], "UNKNOWN")

    def test_max_best_auswertung_fail_closed(self):
        with self.assertRaises(wfm.MonitorInputError):
            wfm.max_best_auswertung({}, {})


class RandTest(unittest.TestCase):
    def test_header_und_verweise(self):
        text = MODUL.read_text(encoding="utf-8")
        flach = re.sub(r"\s+", " ", text)
        for phrase in (
            "V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)",
            "Schöpfung dient dem Erhalt",
            "CLAIM != EVIDENCE",
            "MONITOR != EINGRIFF",
            "DETECTION != AUTHORIZATION",
        ):
            self.assertIn(phrase, text)
        for phrase in ("allowlist-pflichtig je Aktion", "MONITOR != WAHRHEIT"):
            self.assertIn(phrase, flach)
        for modul in ("socket", "urllib", "requests", "http.client"):
            self.assertNotIn("import %s" % modul, text)

    def test_doku_ascii_und_inhalt(self):
        text = DOC.read_text(encoding="utf-8")
        self.assertEqual(text, text.encode("ascii", "strict").decode("ascii"))
        self.assertLess(len(text.encode("utf-8")), 8192)
        for phrase in (
            "V91-WELT-FRIEDENS-MONITOR.v1",
            "KEIN DAEMON",
            "KEIN DATENFEED",
            "GETRENNTE",
            "NUR LESENDE",
            "NO_DUPLICATE_SYSTEMS",
            "ALLEINVERBINDLICHER",
            "MONITOR != EINGRIFF",
            "DETECTION != AUTHORIZATION",
            "ANTRAG != FEED",
            "SCRIPTED != BETRIEB",
            "NICHT_VERFUEGBAR",
        ):
            self.assertIn(phrase, text)


class CliTest(unittest.TestCase):
    def test_self_check_exit_0(self):
        fertig = subprocess.run(
            [sys.executable, str(MODUL), "--self-check"],
            capture_output=True, text=True,
        )
        self.assertEqual(fertig.returncode, 0)
        daten = json.loads(fertig.stdout)
        self.assertEqual(daten["modus"], "read-only")
        self.assertEqual(daten["echte_meldungen"], "NICHT_GEPRUEFT")

    def test_input_error_exit_3(self):
        fertig = subprocess.run(
            [sys.executable, str(MODUL), "--input", "/dev/null"],
            capture_output=True, text=True,
        )
        self.assertEqual(fertig.returncode, 3)


if __name__ == "__main__":
    unittest.main()
