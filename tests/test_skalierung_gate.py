"""
Tests fuer das Stufe-E-Skalierungs-Gate (Kanon:
docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md,
"Stufe E - kontrollierte Skalierung: nur nach reproduzierbaren
Tests, Sicherheitsreview, Wiederherstellungsuebung und
nachgewiesenem Nettonutzen").

Pinnen: 4 Voraussetzungen, BELEGT-Pflicht je Nachweisfeld,
SELBSTFREIGABE-Sperre, Zukunftsdatum fail-closed, UNKNOWN blockt,
CLI-Exitcodes 0/1/2, KEIN Vollzug im Modul (GATE != VOLLZUG).
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from controller import skalierung_gate as sg


def _belegt(quelle="Q", datum="2026-11-30", artefakt="A",
            pruefer=None):
    eintrag = {
        "status": sg.STATUS_BELEGT,
        "quelle": quelle, "datum": datum, "artefakt": artefakt,
    }
    if pruefer is not None:
        eintrag["pruefer"] = pruefer
    return eintrag


def _antrag(**overwrite):
    antrag = {
        "schema": sg.SCHEMA,
        "antragsteller": "agent-a",
        "vorhaben": "pilot-x",
        "WIEDERHOLBARE_TESTS": _belegt(),
        "SICHERHEITSREVIEW": _belegt(pruefer="reviewer-b"),
        "WIEDERHERSTELLUNGSUEBUNG": _belegt(),
        "NETTONUTZEN": _belegt(),
    }
    antrag.update(overwrite)
    return antrag


class VertragTest(unittest.TestCase):
    def test_vier_voraussetzungen_laut_kanon(self):
        self.assertEqual(sg.VORAUSSETZUNGEN, (
            "WIEDERHOLBARE_TESTS", "SICHERHEITSREVIEW",
            "WIEDERHERSTELLUNGSUEBUNG", "NETTONUTZEN"))

    def test_kanon_verweisziel_existiert(self):
        self.assertTrue((ROOT / sg.KANON_VERWEIS).exists(),
                        "Kanon-Verweisziel fehlt")

    def test_vollzugs_primitive_nicht_im_modul(self):
        quelltext = (ROOT / "controller" / "skalierung_gate.py").read_text(
            encoding="utf-8")
        for verboten in ("socket", "subprocess", "urllib",
                         "os.system", "shutil.rmtree"):
            self.assertNotIn(verboten, quelltext,
                             "Vollzugs-Primitive im Gate: " + verboten)


class ValidierungTest(unittest.TestCase):
    def test_vier_vier_belegt_bereit(self):
        befund = sg.pruefe_antrag(_antrag())
        self.assertEqual(befund["verdikt"], sg.BEREIT)
        self.assertEqual(befund["fehlende_belege"], [])
        for name in sg.VORAUSSETZUNGEN:
            self.assertEqual(befund["voraussetzungen"][name]["status"],
                             sg.STATUS_BELEGT)

    def test_eine_luecke_blockiert(self):
        antrag = _antrag(NETTONUTZEN={"status": sg.STATUS_UNKNOWN})
        befund = sg.pruefe_antrag(antrag)
        self.assertEqual(befund["verdikt"], sg.NICHT_BEREIT)
        self.assertEqual(befund["fehlende_belege"], ["NETTONUTZEN"])

    def test_alle_unknown_blockiert(self):
        antrag = _antrag()
        for name in sg.VORAUSSETZUNGEN:
            antrag[name] = {"status": sg.STATUS_UNKNOWN}
        befund = sg.pruefe_antrag(antrag)
        self.assertEqual(befund["verdikt"], sg.NICHT_BEREIT)
        self.assertEqual(len(befund["fehlende_belege"]), 4)

    def test_fehlende_voraussetzung_ist_unknown(self):
        antrag = _antrag()
        del antrag["WIEDERHERSTELLUNGSUEBUNG"]
        befund = sg.pruefe_antrag(antrag)
        self.assertEqual(befund["verdikt"], sg.NICHT_BEREIT)
        self.assertIn("WIEDERHERSTELLUNGSUEBUNG",
                      befund["fehlende_belege"])

    def test_fehlendes_nachweisfeld_fail_closed(self):
        antrag = _antrag()
        antrag["NETTONUTZEN"] = {
            "status": sg.STATUS_BELEGT,
            "quelle": "Q", "datum": "2026-11-30",
        }  # artefakt fehlt
        with self.assertRaises(sg.SkalierungGateError):
            sg.pruefe_antrag(antrag)

    def test_zukunftsdatum_fail_closed(self):
        antrag = _antrag(WIEDERHOLBARE_TESTS=_belegt(datum="2030-01-01"))
        with self.assertRaises(sg.SkalierungGateError):
            sg.pruefe_antrag(antrag)

    def test_unzulaessiges_datum_format_fail_closed(self):
        antrag = _antrag(NETTONUTZEN=_belegt(datum="30.11.2026"))
        with self.assertRaises(sg.SkalierungGateError):
            sg.pruefe_antrag(antrag)

    def test_schema_falsch_fail_closed(self):
        antrag = _antrag()
        antrag["schema"] = "anders"
        with self.assertRaises(sg.SkalierungGateError):
            sg.pruefe_antrag(antrag)

    def test_kein_objekt_fail_closed(self):
        with self.assertRaises(sg.SkalierungGateError):
            sg.pruefe_antrag([1, 2, 3])

    def test_unzulaessiger_status_fail_closed(self):
        antrag = _antrag(WIEDERHOLBARE_TESTS={
            "status": "VIEL_ZU_GUT", "quelle": "Q",
            "datum": "2026-11-30", "artefakt": "A"})
        with self.assertRaises(sg.SkalierungGateError):
            sg.pruefe_antrag(antrag)


class SelbstfreigabeTest(unittest.TestCase):
    def test_selbstreview_blockiert(self):
        antrag = _antrag(SICHERHEITSREVIEW=_belegt(pruefer="agent-a"))
        befund = sg.pruefe_antrag(antrag)
        self.assertEqual(befund["verdikt"], sg.NICHT_BEREIT)
        self.assertIn("SICHERHEITSREVIEW", befund["fehlende_belege"])

    def test_fremdreview_erlaubt(self):
        befund = sg.pruefe_antrag(_antrag())
        self.assertEqual(befund["verdikt"], sg.BEREIT)

    def test_fehlender_pruefer_blockiert(self):
        antrag = _antrag(SICHERHEITSREVIEW=_belegt())
        with self.assertRaises(sg.SkalierungGateError):
            sg.pruefe_antrag(antrag)


class CliTest(unittest.TestCase):
    def _schreibe(self, daten):
        tmp = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8")
        self.addCleanup(pathlib.Path(tmp.name).unlink)
        json.dump(daten, tmp)
        tmp.close()
        return tmp.name

    def test_cli_bereit_exit_0(self):
        pfad = self._schreibe(_antrag())
        r = subprocess.run(
            [sys.executable, "-m", "controller.skalierung_gate", pfad],
            cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(r.returncode, sg.EXIT_BEREIT, r.stderr)
        self.assertIn("BEREIT", r.stdout)

    def test_cli_nicht_bereit_exit_1(self):
        antrag = _antrag(NETTONUTZEN={"status": sg.STATUS_UNKNOWN})
        pfad = self._schreibe(antrag)
        r = subprocess.run(
            [sys.executable, "-m", "controller.skalierung_gate", pfad],
            cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(r.returncode, sg.EXIT_NICHT_BEREIT)
        self.assertIn("FEHLT: NETTONUTZEN", r.stdout)
        self.assertIn("GRENZE:", r.stdout)

    def test_cli_kein_json_exit_2(self):
        tmp = tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8")
        self.addCleanup(pathlib.Path(tmp.name).unlink)
        tmp.write("{kein json")
        tmp.close()
        r = subprocess.run(
            [sys.executable, "-m", "controller.skalierung_gate", tmp.name],
            cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(r.returncode, sg.EXIT_FEHLER)
        self.assertIn("INPUT_ERROR", r.stderr)

    def test_cli_ohne_pfad_exit_2(self):
        r = subprocess.run(
            [sys.executable, "-m", "controller.skalierung_gate"],
            cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(r.returncode, sg.EXIT_FEHLER)
        self.assertIn("INPUT_ERROR", r.stderr)

    def test_cli_self_check(self):
        r = subprocess.run(
            [sys.executable, "-m", "controller.skalierung_gate",
             "--self-check"],
            cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(r.returncode, sg.EXIT_NICHT_BEREIT)
        self.assertIn("SELF-CHECK OK", r.stdout)

    def test_cli_json_rundlauf(self):
        pfad = self._schreibe(_antrag())
        r = subprocess.run(
            [sys.executable, "-m", "controller.skalierung_gate",
             "--json", pfad],
            cwd=str(ROOT), capture_output=True, text=True)
        self.assertEqual(r.returncode, sg.EXIT_BEREIT)
        befund = json.loads(r.stdout)
        self.assertEqual(befund["verdikt"], sg.BEREIT)
        self.assertEqual(befund["schema"], sg.SCHEMA)


if __name__ == "__main__":
    unittest.main()
