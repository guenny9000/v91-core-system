#!/usr/bin/env python3
"""Tests - Energy-Charts-Ledger-Auswertung (nur-lesende Ist-Aufnahme).

Fixtures bauen ECHTE HashChainLedger-Dateien mit dem echten Schreiber
(controller/ledger.py HashChainLedger.append), damit Ketten-Verifikation
und Payload-Format nicht nachgebaut, sondern wiederverwendet werden
(NO_DUPLICATE_SYSTEMS). Kein Netz, keine echten Abrufe: Testwerte in
tmp-Verzeichnissen, KEINE System-Messwerte. Der Bestands-Pin-Test liest
das ECHTE Repository-Ledger mit festem Fenster bis_seq=43, damit spaetere
RESOURCE_DAILY-Appends den Pin nicht brechen (FENSTER == FEST).
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from ledger import HashChainLedger  # noqa: E402
from energy_charts_auswertung import (  # noqa: E402
    AuswertungError,
    auswertung,
    auswertung_datei,
    lade_records,
)

ECHTES_LEDGER = os.path.join(
    os.path.dirname(__file__), "..", "docs", "ledgers", "energy-charts-pilot-2026-11-29.jsonl"
)


def _payload(metrik, wert, status="VALID", quelle_ts="2026-12-01T00:00:00+00:00"):
    return {
        "ablauf_ts_utc": "2026-12-01T00:00:00+00:00",
        "abruf_ohne_key": True,
        "einheit": "anteil" if metrik == "demo_anteil" else "MW",
        "honesty_limits": "CLAIM != EVIDENCE, ANBIETERWERT != EIGENE MESSUNG",
        "metrik": metrik,
        "quelle": "energy-charts",
        "quelle_ts": quelle_ts,
        "region": "de",
        "sensor_id": "energy-charts:de",
        "status": status,
        "validierungs_grenzen": {"max": 1.0, "min": 0.0},
        "wert": wert,
        "zeitfenster_stunden": 24,
    }


def _ledger_schreiben(payloads, verzeichnis, name="test_ledger.jsonl"):
    pfad = os.path.join(verzeichnis, name)
    instanz = HashChainLedger(pfad)
    for p in payloads:
        instanz.append(p, timestamp="2026-12-01T00:00:00+00:00")
    return pfad


class EnergyChartsAuswertungTests(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.verzeichnis = self._tmp.name

    def test_statistik_handgerechnet(self):
        pfad = _ledger_schreiben(
            [
                _payload("demo_anteil", 0.2, quelle_ts="2026-12-01T00:00:00+00:00"),
                _payload("demo_anteil", 0.4, quelle_ts="2026-12-02T00:00:00+00:00"),
                _payload("demo_anteil", 0.6, quelle_ts="2026-12-03T00:00:00+00:00"),
            ],
            self.verzeichnis,
        )
        ergebnis = auswertung_datei(pfad)
        eintrag = ergebnis["metriken"]["demo_anteil"]
        self.assertEqual(eintrag["status"], "AUSGEWERTET")
        self.assertEqual(eintrag["n_gueltig"], 3)
        self.assertEqual(eintrag["min"], 0.2)
        self.assertEqual(eintrag["max"], 0.6)
        self.assertEqual(eintrag["median"], 0.4)
        self.assertEqual(eintrag["mittelwert"], 0.4)
        self.assertEqual(eintrag["erste_quelle_ts"], "2026-12-01T00:00:00+00:00")
        self.assertEqual(eintrag["letzte_quelle_ts"], "2026-12-03T00:00:00+00:00")
        self.assertEqual(eintrag["seq_bereich"], [0, 2])
        self.assertEqual(ergebnis["bewertung"], "ANBIETERWERT")
        self.assertEqual(ergebnis["verarbeitung"], "CALCULATED")

    def test_nicht_geprueft_ausgeschlossen_und_gezaehlt(self):
        pfad = _ledger_schreiben(
            [
                _payload("demo_anteil", 0.5),
                _payload("demo_anteil", None, status="NICHT_GEPRUEFT"),
                _payload("demo_anteil", None, status="NICHT_GEPRUEFT"),
            ],
            self.verzeichnis,
        )
        ergebnis = auswertung_datei(pfad)
        eintrag = ergebnis["metriken"]["demo_anteil"]
        self.assertEqual(eintrag["n_records"], 3)
        self.assertEqual(eintrag["n_gueltig"], 1)
        self.assertEqual(eintrag["status_zaehler"]["NICHT_GEPRUEFT"], 2)
        self.assertEqual(eintrag["min"], 0.5)
        self.assertEqual(eintrag["max"], 0.5)
        self.assertTrue(ergebnis["keine_imputation"])

    def test_nur_nicht_geprueft_bleibt_nicht_geprueft(self):
        pfad = _ledger_schreiben(
            [_payload("demo_anteil", None, status="NICHT_GEPRUEFT")],
            self.verzeichnis,
        )
        ergebnis = auswertung_datei(pfad)
        eintrag = ergebnis["metriken"]["demo_anteil"]
        self.assertEqual(eintrag["status"], "NICHT_GEPRUEFT")
        self.assertNotIn("min", eintrag)
        self.assertNotIn("mittelwert", eintrag)

    def test_kaputte_kette_fail_closed(self):
        pfad = _ledger_schreiben(
            [_payload("demo_anteil", 0.2), _payload("demo_anteil", 0.4)],
            self.verzeichnis,
        )
        with open(pfad, encoding="utf-8") as fh:
            zeilen = fh.readlines()
        zeilen[1] = zeilen[1].replace("0.4", "0.9")
        kaputt = os.path.join(self.verzeichnis, "kaputt.jsonl")
        with open(kaputt, "w", encoding="utf-8") as fh:
            fh.writelines(zeilen)
        with self.assertRaises(AuswertungError) as ctx:
            auswertung_datei(kaputt)
        self.assertIn("KETTE_UNGUELTIG", str(ctx.exception))

    def test_malformed_zeile_fail_closed(self):
        pfad = _ledger_schreiben([_payload("demo_anteil", 0.2)], self.verzeichnis)
        with open(pfad, "a", encoding="utf-8") as fh:
            fh.write("{kein json\n")
        with self.assertRaises(AuswertungError):
            lade_records(pfad)

    def test_fehlende_datei_fail_closed(self):
        with self.assertRaises(AuswertungError):
            lade_records(os.path.join(self.verzeichnis, "gibt_es_nicht.jsonl"))

    def test_bis_seq_fenster(self):
        pfad = _ledger_schreiben(
            [
                _payload("demo_anteil", 0.2, quelle_ts="2026-12-01T00:00:00+00:00"),
                _payload("demo_anteil", 0.4, quelle_ts="2026-12-02T00:00:00+00:00"),
                _payload("demo_anteil", 0.6, quelle_ts="2026-12-03T00:00:00+00:00"),
                _payload("demo_anteil", 0.8, quelle_ts="2026-12-04T00:00:00+00:00"),
            ],
            self.verzeichnis,
        )
        ergebnis = auswertung_datei(pfad, bis_seq=2)
        eintrag = ergebnis["metriken"]["demo_anteil"]
        self.assertEqual(ergebnis["n_records_fenster"], 3)
        self.assertEqual(ergebnis["bis_seq"], 2)
        self.assertEqual(eintrag["max"], 0.6)
        self.assertEqual(eintrag["letzte_quelle_ts"], "2026-12-03T00:00:00+00:00")

    def test_bis_seq_ungueltig_fail_closed(self):
        with self.assertRaises(AuswertungError):
            auswertung([{"seq": 0, "payload": _payload("demo_anteil", 0.1)}], bis_seq=-1)

    def test_unendliche_werte_zahlen_nicht_als_gueltig(self):
        records = [
            {"seq": 0, "payload": _payload("demo_last_mw", float("inf"))},
            {"seq": 1, "payload": _payload("demo_last_mw", None, status="NICHT_GEPRUEFT")},
        ]
        ergebnis = auswertung(records)
        eintrag = ergebnis["metriken"]["demo_last_mw"]
        self.assertEqual(eintrag["status"], "NICHT_GEPRUEFT")
        self.assertNotIn("min", eintrag)

    def test_cli_json_und_exitcodes(self):
        pfad = _ledger_schreiben(
            [
                _payload("demo_anteil", 0.2, quelle_ts="2026-12-01T00:00:00+00:00"),
                _payload("demo_anteil", 0.6, quelle_ts="2026-12-02T00:00:00+00:00"),
            ],
            self.verzeichnis,
        )
        repo_wurzel = os.path.join(os.path.dirname(__file__), "..")
        lauf = subprocess.run(
            [sys.executable, "-m", "controller.energy_charts_auswertung", "--ledger", pfad],
            capture_output=True, text=True, cwd=repo_wurzel,
        )
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        ergebnis = json.loads(lauf.stdout)
        self.assertEqual(ergebnis["schema"], "v91.energy_charts_auswertung.v1")
        self.assertEqual(ergebnis["metriken"]["demo_anteil"]["max"], 0.6)

        with open(pfad, encoding="utf-8") as fh:
            zeilen = fh.readlines()
        zeilen[0] = zeilen[0].replace("0.2", "0.5")
        kaputt = os.path.join(self.verzeichnis, "kaputt.jsonl")
        with open(kaputt, "w", encoding="utf-8") as fh:
            fh.writelines(zeilen)
        lauf_rot = subprocess.run(
            [sys.executable, "-m", "controller.energy_charts_auswertung", "--ledger", kaputt],
            capture_output=True, text=True, cwd=repo_wurzel,
        )
        self.assertEqual(lauf_rot.returncode, 2)
        self.assertIn("KETTE_UNGUELTIG", lauf_rot.stderr)

    def test_cli_self_check_exit_0(self):
        repo_wurzel = os.path.join(os.path.dirname(__file__), "..")
        lauf = subprocess.run(
            [sys.executable, "-m", "controller.energy_charts_auswertung", "--self-check"],
            capture_output=True, text=True, cwd=repo_wurzel,
        )
        self.assertEqual(lauf.returncode, 0, lauf.stderr)
        ergebnis = json.loads(lauf.stdout)
        self.assertEqual(ergebnis["self_check"], "PASS")
        self.assertEqual(ergebnis["echter_bestand"], "NICHT_GEPRUEFT")

    def test_echtes_ledger_fenster_bis_seq_43(self):
        """Bestands-Pin am ECHTEN Repository-Ledger, festes Fenster seq 0..43
        (Stand 19.12.2026). Spaetere Appends aendern das Fenster nicht."""
        ergebnis = auswertung_datei(ECHTES_LEDGER, bis_seq=43)
        self.assertEqual(ergebnis["n_records_fenster"], 44)
        anteil = ergebnis["metriken"]["erneuerbar_anteil_erzeugung"]
        last = ergebnis["metriken"]["netzlast_mw"]
        self.assertEqual(anteil["n_gueltig"], 19)
        self.assertEqual(anteil["status_zaehler"], {"VALID": 19, "NICHT_GEPRUEFT": 3})
        self.assertEqual(anteil["min"], 0.184)
        self.assertEqual(anteil["max"], 0.718)
        self.assertEqual(anteil["median"], 0.481)
        self.assertEqual(anteil["mittelwert"], 0.4663)
        self.assertEqual(anteil["erste_quelle_ts"], "2026-11-29T18:00:00+00:00")
        self.assertEqual(anteil["letzte_quelle_ts"], "2026-12-19T01:00:00+00:00")
        self.assertEqual(last["n_gueltig"], 22)
        self.assertEqual(last["min"], 46526.3)
        self.assertEqual(last["max"], 63644.6)
        self.assertEqual(last["median"], 51970.35)
        self.assertEqual(last["mittelwert"], 51801.3818)
        self.assertEqual(last["letzte_quelle_ts"], "2026-12-19T01:00:00+00:00")

    def test_doku_ascii_pure(self):
        doku = os.path.join(os.path.dirname(__file__), "..", "docs", "V91-EC-LEDGER-AUSWERTUNG-2026-12-19.md")
        with open(doku, "rb") as fh:
            inhalt = fh.read()
        self.assertTrue(inhalt.decode("ascii", errors="strict"), "Doku muss ASCII-pure sein")


if __name__ == "__main__":
    unittest.main()
