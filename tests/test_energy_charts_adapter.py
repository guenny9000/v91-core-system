"""
Tests fuer controller/energy_charts_adapter.py (erster ECHTER
Netzstrom-Datenzug 29.11.2026, Fraunhofer-ISE-API public_power,
Land 'de'): URL-Fensterbau, LETZTER-SLOT-Auswahl, exakte
Prozent->Anteil-Skala, fail-closed bei fehlenden Typen/leeren
Reihen/nicht-endlichen Werten, VALID- und UNKNOWN-Records im
tempdir-Ledger, REUSE-Pins, CLI-Exit-Codes.
ANBIETERWERT != EIGENE MESSUNG, RECORD == LETZTER SLOT, KEIN_NETZ.

Fixture: ECHTER begrenzter API-Auszug vom 29.11.2026 (letzte 4
Slots des 24h-Fensters, Typen Wind onshore/Solar/Load/Renewable
share of generation), kompakt JSON-escaped, ASCII-pure.
"""
import json
import sys
import tempfile
import unittest
from io import StringIO
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller import ledger
from controller import energy_charts_adapter as eca

# ECHTER energy-charts-Auszug vom 29.11.2026 (kein erfundenes Beispiel).
EC_FIXTURE = "{\"unix_seconds\":[1795904100,1795905000,1795905900,1795906800],\"production_types\":[{\"name\":\"Wind onshore\",\"data\":[29084.8,29080.2,29165.4,28914.2]},{\"name\":\"Solar\",\"data\":[0.0,0.0,0.0,0.0]},{\"name\":\"Load\",\"data\":[54315.6,53980.1,53437.6,51965.2]},{\"name\":\"Renewable share of generation\",\"data\":[64.8,64.8,64.9,65.0]}],\"deprecated\":false}"

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
LETZTER_SLOT_TS = "2026-11-28T23:00:00+00:00"


class BuildUrlTest(unittest.TestCase):
    def test_url_hat_24h_fenster_und_land(self):
        url = eca.build_url("de", NOW)
        self.assertTrue(url.startswith("https://api.energy-charts.info/public_power?"))
        self.assertIn("country=de", url)
        self.assertIn("start=", url)
        self.assertIn("end=", url)

    def test_land_normalisiert_und_validiert(self):
        self.assertIn("country=de", eca.build_url("DE", NOW))
        for bad in ("", "deu", "d1", "d"):
            with self.assertRaises(ValueError):
                eca.build_url(bad, NOW)

    def test_naive_now_fail_closed(self):
        with self.assertRaises(ValueError):
            eca.build_url("de", datetime(2026, 11, 29, 12, 0))


class LetzterWertTest(unittest.TestCase):
    def test_anteil_letzter_slot_mit_skala(self):
        fund = eca.letzter_wert(EC_FIXTURE, "erneuerbar_anteil_erzeugung")
        self.assertEqual(fund["rohwert"], 65.0)
        self.assertEqual(fund["skala"], 0.01)
        self.assertEqual(fund["quelle_ts"], LETZTER_SLOT_TS)

    def test_last_mw_ohne_skala(self):
        fund = eca.letzter_wert(EC_FIXTURE, "netzlast_mw")
        self.assertEqual(fund["rohwert"], 51965.2)
        self.assertEqual(fund["skala"], 1.0)
        self.assertEqual(fund["quelle_ts"], LETZTER_SLOT_TS)

    def test_fehlender_typ_leer(self):
        kaputt = json.loads(EC_FIXTURE)
        kaputt["production_types"] = [t for t in kaputt["production_types"] if t["name"] != "Load"]
        self.assertEqual(eca.letzter_wert(json.dumps(kaputt), "netzlast_mw"), {})

    def test_leere_datenreihe_leer(self):
        kaputt = json.loads(EC_FIXTURE)
        for t in kaputt["production_types"]:
            t["data"] = []
        self.assertEqual(eca.letzter_wert(json.dumps(kaputt), "netzlast_mw"), {})

    def test_nicht_endlicher_wert_leer(self):
        kaputt = json.loads(EC_FIXTURE)
        for t in kaputt["production_types"]:
            if t["name"] == "Load":
                t["data"] = ["NaN", 1.0, 2.0, "x"]
        self.assertEqual(eca.letzter_wert(json.dumps(kaputt), "netzlast_mw"), {})

    def test_kein_json_leer(self):
        self.assertEqual(eca.letzter_wert("kein json", "netzlast_mw"), {})

    def test_unbekannte_metrik_rejected(self):
        with self.assertRaises(ValueError):
            eca.letzter_wert(EC_FIXTURE, "andere_metrik")


class PollOnceTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ledger_path = str(Path(self._tmp.name) / "pilot.jsonl")
        self.ledger_inst = ledger.HashChainLedger(self.ledger_path)

    def tearDown(self):
        self._tmp.cleanup()

    def test_real_fixture_produces_valid_anteil_record(self):
        record = eca.poll_once(self.ledger_inst, "erneuerbar_anteil_erzeugung",
                               "de", fetch=lambda url: EC_FIXTURE, now=NOW)
        self.assertEqual(record["status"], "VALID")
        self.assertEqual(record["wert"], 0.65)
        self.assertEqual(record["region"], "de")
        self.assertEqual(record["sensor_id"], "energy-charts:de")
        self.assertEqual(record["quelle_ts"], LETZTER_SLOT_TS)
        self.assertTrue(record["abruf_ohne_key"])
        self.assertEqual(record["zeitfenster_stunden"], 24)

    def test_real_fixture_produces_valid_netzlast_record(self):
        record = eca.poll_once(self.ledger_inst, "netzlast_mw",
                               "de", fetch=lambda url: EC_FIXTURE, now=NOW)
        self.assertEqual(record["status"], "VALID")
        self.assertEqual(record["wert"], 51965.2)
        self.assertEqual(record["einheit"], "MW")

    def test_records_in_hashchain_ledger(self):
        eca.poll_batch(self.ledger_inst,
                       ["erneuerbar_anteil_erzeugung", "netzlast_mw"],
                       "de", fetch=lambda url: EC_FIXTURE, now=NOW)
        report = ledger.verify_chain(self.ledger_path)
        self.assertTrue(report["chain_valid"])
        self.assertEqual(report["records_checked"], 2)

    def test_fetch_failure_yields_explicit_unknown_record(self):
        def _kaputt(_url):
            raise OSError("netz weg")
        record = eca.poll_once(self.ledger_inst, "netzlast_mw", "de",
                               fetch=_kaputt, now=NOW)
        self.assertEqual(record["status"], "NICHT_GEPRUEFT")
        self.assertIsNone(record["wert"])
        self.assertEqual(record["fehler_status"], "QUARANTINE")

    def test_unlesbare_antwort_yields_unknown_not_zero(self):
        record = eca.poll_once(self.ledger_inst, "netzlast_mw", "de",
                               fetch=lambda url: "kein json", now=NOW)
        self.assertEqual(record["status"], "NICHT_GEPRUEFT")
        self.assertIsNone(record["wert"])

    def test_ungueltiges_land_fail_closed(self):
        with self.assertRaises(ValueError):
            eca.poll_once(self.ledger_inst, "netzlast_mw", "deu",
                          fetch=lambda url: EC_FIXTURE, now=NOW)

    def test_unbekannte_metrik_fail_closed(self):
        with self.assertRaises(ValueError):
            eca.poll_once(self.ledger_inst, "andere_metrik", "de",
                          fetch=lambda url: EC_FIXTURE, now=NOW)


class ReuseAndCliTest(unittest.TestCase):
    def test_delegates_to_canonical_validation(self):
        source = (Path(__file__).resolve().parents[1] / "controller" / "energy_charts_adapter.py").read_text(encoding="utf-8")
        self.assertIn("validate_measurement", source)
        self.assertIn("measurement_ingest.RawMeasurement", source)
        self.assertNotIn("import hashlib", source)

    def test_self_check_exit_zero_und_felder(self):
        out = StringIO()
        with redirect_stdout(out):
            code = eca.main(["--self-check"])
        self.assertEqual(code, 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report["betrieb"], "NICHT_GEPRUEFT")
        self.assertFalse(report["netz_im_selbstcheck"])
        self.assertEqual(report["fenster_stunden"], 24)
        self.assertIn("beispiel_url", report)

    def test_poll_ohne_ledger_usage_error(self):
        self.assertEqual(eca.main(["--poll", "netzlast_mw"]), 1)

    def test_keine_aktion_usage_error(self):
        self.assertEqual(eca.main([]), 1)


if __name__ == "__main__":
    unittest.main()
