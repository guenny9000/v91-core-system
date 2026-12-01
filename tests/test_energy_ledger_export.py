#!/usr/bin/env python3
"""Tests - Energy-Charts-Ledger -> impact-Zeilen Export (durchgaengige Kette).

Fixtures bauen ECHTE HashChainLedger-Dateien mit dem echten Schreiber
(controller/ledger.py HashChainLedger.append), damit Ketten-Verifikation
und Payload-Format nicht nachgebaut, sondern wiederverwendet werden
(NO_DUPLICATE_SYSTEMS). Kein Netz, keine echten Abrufe: Die Werte sind
erkennbare Testwerte in tmp-Verzeichnissen, KEINE System-Messwerte.
"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from ledger import HashChainLedger  # noqa: E402
import impact  # noqa: E402
from energy_ledger_export import (  # noqa: E402
    DEFAULT_SOURCE_TYPE,
    SCHEMA,
    export_messreihe,
    lade_records,
    main as cli_main,
    schreibe_csv,
    self_check,
)


def _payload(tag, wert, status="VALID", metrik="netzlast_mw", quelle_ts=None):
    return {
        "ablauf_ts_utc": f"2026-11-2{tag}T19:52:25.361904+00:00",
        "abruf_ohne_key": True,
        "einheit": "MW",
        "honesty_limits": "CLAIM != EVIDENCE, ANBIETERWERT != EIGENE MESSUNG",
        "metrik": metrik,
        "quelle": "energy-charts",
        "quelle_ts": quelle_ts or f"2026-11-2{tag}T18:00:00+00:00",
        "region": "de",
        "sensor_id": "energy-charts:de",
        "status": status,
        "validierungs_grenzen": {"max": 200000, "min": 0},
        "wert": wert,
        "zeitfenster_stunden": 24,
    }


def _ledger_schreiben(payloads, verzeichnis, name="test_ledger.jsonl"):
    pfad = os.path.join(verzeichnis, name)
    instanz = HashChainLedger(pfad)
    for p in payloads:
        instanz.append(p, timestamp="2026-12-01T00:00:00+00:00")
    return pfad


class EnergyLedgerExportTests(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.verzeichnis = self._tmp.name

    def test_export_nur_angegebene_metrik(self):
        pfad = _ledger_schreiben(
            [_payload(1, 63644.6), _payload(2, 61000.0), _payload(3, 54104.6),
             _payload(4, 12.3, metrik="erneuerbar_anteil")],
            self.verzeichnis)
        report = export_messreihe(pfad, "netzlast_mw")
        self.assertEqual(report["schema"], SCHEMA)
        self.assertEqual(report["anzahl_rows"], 3)
        self.assertEqual(report["andere_metriken"], {"erneuerbar_anteil": 1})
        self.assertEqual(report["status"], "EXPORTIERT")
        self.assertEqual([r["value"] for r in report["rows"]],
                         ["63644.6", "61000.0", "54104.6"])

    def test_nicht_valid_ausgeschlossen_und_ausgewiesen(self):
        pfad = _ledger_schreiben(
            [_payload(1, 63644.6),
             _payload(2, 60000.0, status="NICHT_GEPRUEFT"),
             _payload(3, 54104.6)],
            self.verzeichnis)
        report = export_messreihe(pfad, "netzlast_mw")
        self.assertEqual(report["anzahl_rows"], 2)
        self.assertEqual(report["ausgeschlossen_nach_status"], {"NICHT_GEPRUEFT": 1})

    def test_kaputte_kette_fail_closed(self):
        pfad = _ledger_schreiben([_payload(1, 63644.6), _payload(2, 54104.6)],
                                 self.verzeichnis)
        with open(pfad, encoding="utf-8") as fh:
            zeilen = fh.readlines()
        satz = json.loads(zeilen[1])
        satz["payload"]["wert"] = 1.0  # Nachtraegliche Aenderung ohne neue Hashes
        zeilen[1] = json.dumps(satz, sort_keys=True) + "\n"
        with open(pfad, "w", encoding="utf-8") as fh:
            fh.writelines(zeilen)
        with self.assertRaises(ValueError):
            export_messreihe(pfad, "netzlast_mw")

    def test_ledger_fehlt_fail_closed(self):
        with self.assertRaises(ValueError):
            export_messreihe(os.path.join(self.verzeichnis, "fehlt.jsonl"),
                             "netzlast_mw")

    def test_naive_quelle_ts_fail_closed(self):
        pfad = _ledger_schreiben(
            [_payload(1, 63644.6, quelle_ts="2026-11-21T18:00:00")],
            self.verzeichnis)
        with self.assertRaises(ValueError):
            export_messreihe(pfad, "netzlast_mw")

    def test_fehlender_wert_fail_closed(self):
        payload = _payload(1, 63644.6)
        del payload["wert"]
        pfad = _ledger_schreiben([payload], self.verzeichnis)
        with self.assertRaises(ValueError):
            export_messreihe(pfad, "netzlast_mw")

    def test_nicht_endlicher_wert_fail_closed(self):
        pfad = _ledger_schreiben([_payload(1, float("nan"))], self.verzeichnis)
        with self.assertRaises(ValueError):
            export_messreihe(pfad, "netzlast_mw")

    def test_wert_ausserhalb_eigener_grenzen_fail_closed(self):
        pfad = _ledger_schreiben([_payload(1, 999999.0)], self.verzeichnis)
        with self.assertRaises(ValueError):
            export_messreihe(pfad, "netzlast_mw")

    def test_unbekannte_metrik_leer_nicht_geprueft(self):
        pfad = _ledger_schreiben([_payload(1, 63644.6)], self.verzeichnis)
        report = export_messreihe(pfad, "gibt_es_nicht")
        self.assertEqual(report["anzahl_rows"], 0)
        self.assertEqual(report["status"], "NICHT_GEPRUEFT")
        self.assertEqual(report["rows"], [])

    def test_quelltyp_validiert(self):
        pfad = _ledger_schreiben([_payload(1, 63644.6)], self.verzeichnis)
        with self.assertRaises(ValueError):
            export_messreihe(pfad, "netzlast_mw", source_type="fantasie")

    def test_rows_vereint_und_deterministisch_sortiert(self):
        # quelle_ts absichtlich unsortiert: 23 vor 21 vor 22
        pfad = _ledger_schreiben(
            [_payload(3, 54104.6), _payload(1, 63644.6), _payload(2, 61000.0)],
            self.verzeichnis)
        report = export_messreihe(pfad, "netzlast_mw")
        zeitstempel = [r["timestamp"] for r in report["rows"]]
        self.assertEqual(zeitstempel, sorted(zeitstempel))
        self.assertEqual(zeitstempel[0], "2026-11-21T18:00:00+00:00")

    def test_rows_format_ist_impact_kompatibel(self):
        pfad = _ledger_schreiben([_payload(1, 63644.6), _payload(2, 54104.6)],
                                 self.verzeichnis)
        report = export_messreihe(pfad, "netzlast_mw")
        samples, abgelehnt = impact._parse(report["rows"])
        self.assertEqual(abgelehnt, 0)
        self.assertEqual(len(samples), 2)
        self.assertEqual(report["source_type"], DEFAULT_SOURCE_TYPE)

    def test_csv_schreiben_und_mit_impact_zuruecklesen(self):
        pfad = _ledger_schreiben([_payload(1, 63644.6), _payload(2, 54104.6)],
                                 self.verzeichnis)
        report = export_messreihe(pfad, "netzlast_mw")
        csv_pfad = os.path.join(self.verzeichnis, "export.csv")
        nachweis = schreibe_csv(report, csv_pfad)
        self.assertEqual(nachweis["geschriebene_zeilen"], 2)
        self.assertEqual(nachweis["csv_header"], "timestamp,value,source_type")
        geladen = impact.load_csv(csv_pfad)
        samples, abgelehnt = impact._parse(geladen)
        self.assertEqual(abgelehnt, 0)
        self.assertEqual(len(samples), 2)
        self.assertAlmostEqual(samples[0][1], 63644.6, places=4)

    def test_csv_ohne_report_schema_fail_closed(self):
        csv_pfad = os.path.join(self.verzeichnis, "x.csv")
        with self.assertRaises(ValueError):
            schreibe_csv({"schema": "falsch", "rows": []}, csv_pfad)

    def test_lade_records_zaehlt_gepruefte_kette(self):
        pfad = _ledger_schreiben([_payload(1, 63644.6), _payload(2, 54104.6)],
                                 self.verzeichnis)
        records = lade_records(pfad)
        self.assertEqual(len(records), 2)
        self.assertEqual([seq for seq, _ in records], [0, 1])

    def test_self_check_ohne_netz_und_datei(self):
        ergebnis = self_check()
        self.assertEqual(ergebnis["schema"], SCHEMA)
        self.assertFalse(ergebnis["netz_im_selbstcheck"])
        self.assertIn("ledger.verify_chain", ergebnis["reuse"])
        self.assertEqual(ergebnis["feld_abbildung"]["timestamp"], "quelle_ts")

    def test_cli_export_schreibt_csv(self):
        pfad = _ledger_schreiben([_payload(1, 63644.6)], self.verzeichnis)
        csv_pfad = os.path.join(self.verzeichnis, "cli.csv")
        code = cli_main(["--export", "netzlast_mw", "--ledger", pfad,
                         "--out", csv_pfad])
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(csv_pfad))
        samples, abgelehnt = impact._parse(impact.load_csv(csv_pfad))
        self.assertEqual((len(samples), abgelehnt), (1, 0))

    def test_cli_ohne_aktion_ist_eingabefehler(self):
        self.assertEqual(cli_main([]), 1)

    def test_cli_unzulaessiger_quelltyp_ist_eingabefehler(self):
        pfad = _ledger_schreiben([_payload(1, 63644.6)], self.verzeichnis)
        csv_pfad = os.path.join(self.verzeichnis, "cli2.csv")
        code = cli_main(["--export", "netzlast_mw", "--ledger", pfad,
                         "--out", csv_pfad, "--source-type", "fantasie"])
        self.assertEqual(code, 1)
        self.assertFalse(os.path.exists(csv_pfad))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()