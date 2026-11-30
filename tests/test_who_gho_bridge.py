"""
Tests fuer controller/who_gho_bridge.py (erster ECHTER WHO-GHO-
Datenzug 29.11.2026): URL-Bau, deterministische Transformation
(SEX_BTSX, juengster TimeDim, TimeDimensionEnd als quelle_ts),
fail-closed bei Mehrdeutigkeit/Unlesbarkeit, Delegation an
who_stats_adapter.poll_once (REUSE, keine zweite Validierung),
ECHT-Ledger-Record im tempdir, CLI-Exit-Codes.
KATALOG != SENSOR, JAHRWERT != LIVE, KEIN_NETZ_IN_TESTS.

Fixture: begrenzter ECHTER GHO-Auszug (Abruf 29.11.2026,
WHOSIS_000001 / DEU; 2 SEX_BTSX-Saetze 2022+2023 und 1 SEX_FMLE-
Satz 2016), kompakt JSON-escaped, ASCII-pure.
"""
import importlib.util
import json
import sys
import tempfile
import unittest
from io import StringIO
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller import ledger
from controller import who_gho_bridge as bridge

# ECHTER GHO-Auszug vom 29.11.2026 (kein erfundenes Beispiel).
GHO_FIXTURE = "{\"@odata.context\": \"https://ghoapi.azureedge.net/api/$metadata#WHOSIS_000001\", \"value\": [{\"Id\": 1243707, \"IndicatorCode\": \"WHOSIS_000001\", \"SpatialDimType\": \"COUNTRY\", \"SpatialDim\": \"DEU\", \"TimeDimType\": \"YEAR\", \"ParentLocationCode\": \"EUR\", \"ParentLocation\": \"Europe\", \"Dim1Type\": \"SEX\", \"TimeDim\": 2022, \"Dim1\": \"SEX_BTSX\", \"Dim2Type\": null, \"Dim2\": null, \"Dim3Type\": null, \"Dim3\": null, \"DataSourceDimType\": null, \"DataSourceDim\": null, \"Value\": \"80.5 [80.4-80.7]\", \"NumericValue\": 80.5, \"Low\": 80.4, \"High\": 80.7, \"Comments\": null, \"Date\": \"2026-10-01T16:11:13.08+02:00\", \"TimeDimensionValue\": \"2022\", \"TimeDimensionBegin\": \"2022-01-01T00:00:00+01:00\", \"TimeDimensionEnd\": \"2022-12-31T00:00:00+01:00\"}, {\"Id\": 1243708, \"IndicatorCode\": \"WHOSIS_000001\", \"SpatialDimType\": \"COUNTRY\", \"SpatialDim\": \"DEU\", \"TimeDimType\": \"YEAR\", \"ParentLocationCode\": \"EUR\", \"ParentLocation\": \"Europe\", \"Dim1Type\": \"SEX\", \"TimeDim\": 2023, \"Dim1\": \"SEX_BTSX\", \"Dim2Type\": null, \"Dim2\": null, \"Dim3Type\": null, \"Dim3\": null, \"DataSourceDimType\": null, \"DataSourceDim\": null, \"Value\": \"81 [80.2-81.8]\", \"NumericValue\": 81.0, \"Low\": 80.2, \"High\": 81.8, \"Comments\": null, \"Date\": \"2026-10-01T16:11:13.08+02:00\", \"TimeDimensionValue\": \"2023\", \"TimeDimensionBegin\": \"2023-01-01T00:00:00+01:00\", \"TimeDimensionEnd\": \"2023-12-31T00:00:00+01:00\"}, {\"Id\": 7462837, \"IndicatorCode\": \"WHOSIS_000001\", \"SpatialDimType\": \"COUNTRY\", \"SpatialDim\": \"DEU\", \"TimeDimType\": \"YEAR\", \"ParentLocationCode\": \"EUR\", \"ParentLocation\": \"Europe\", \"Dim1Type\": \"SEX\", \"TimeDim\": 2016, \"Dim1\": \"SEX_FMLE\", \"Dim2Type\": null, \"Dim2\": null, \"Dim3Type\": null, \"Dim3\": null, \"DataSourceDimType\": null, \"DataSourceDim\": null, \"Value\": \"83 [82.9-83.1]\", \"NumericValue\": 83.0, \"Low\": 82.9, \"High\": 83.1, \"Comments\": null, \"Date\": \"2026-10-01T16:11:13.08+02:00\", \"TimeDimensionValue\": \"2016\", \"TimeDimensionBegin\": \"2016-01-01T00:00:00+01:00\", \"TimeDimensionEnd\": \"2016-12-31T00:00:00+01:00\"}]}"

METRIC = "lebenserwartung_jahre"


class UrlBuilderTest(unittest.TestCase):
    def test_url_form_deu(self):
        url = bridge.url_builder(METRIC, "DEU")
        self.assertEqual(url, "https://ghoapi.azureedge.net/api/WHOSIS_000001?$filter=SpatialDim%20eq%20%27DEU%27")

    def test_region_lowercase_is_normalized(self):
        self.assertIn("%27DEU%27", bridge.url_builder(METRIC, "deu"))

    def test_url_ohne_rohe_leerzeichen(self):
        self.assertNotIn(" ", bridge.url_builder(METRIC, "DEU"))

    def test_invalid_regions_fail_closed(self):
        for bad in ("", "DE", "DEUT", "D1U", "D EU"):
            with self.assertRaises(ValueError):
                bridge.url_builder(METRIC, bad)

    def test_unknown_metric_fails_closed(self):
        with self.assertRaises(ValueError):
            bridge.url_builder("unbekannte_metrik", "DEU")

    def test_closed_indicator_catalog(self):
        self.assertEqual(sorted(bridge.GHO_INDICATORS), [METRIC])


class TransformTest(unittest.TestCase):
    def test_picks_latest_btsx_year(self):
        payload = bridge.transform_gho_response(GHO_FIXTURE, METRIC)
        self.assertEqual(payload["values"][METRIC], 81.0)
        self.assertEqual(payload["values"]["as_of"], "2023-12-31T00:00:00+01:00")

    def test_female_only_yields_empty_values(self):
        only_f = json.dumps({"value": [json.loads(GHO_FIXTURE)["value"][2]]})
        payload = bridge.transform_gho_response(only_f, METRIC)
        self.assertEqual(payload["values"], {})

    def test_non_json_yields_empty_values(self):
        self.assertEqual(bridge.transform_gho_response("kein json", METRIC), {"values": {}})

    def test_ambiguous_regions_yield_empty_values(self):
        doppel = json.loads(GHO_FIXTURE)
        doppel["value"].append(dict(doppel["value"][0], SpatialDim="FRA", Id=1))
        payload = bridge.transform_gho_response(json.dumps(doppel), METRIC)
        self.assertEqual(payload["values"], {})

    def test_nonfinite_numeric_value_ignored(self):
        kaputt = json.loads(GHO_FIXTURE)
        kaputt["value"] = [dict(kaputt["value"][1], NumericValue="NaN")]
        payload = bridge.transform_gho_response(json.dumps(kaputt), METRIC)
        self.assertEqual(payload["values"], {})

    def test_unknown_metric_rejected(self):
        with self.assertRaises(ValueError):
            bridge.transform_gho_response(GHO_FIXTURE, "andere_metrik")


class PollGhoTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.ledger_path = str(Path(self._tmp.name) / "pilot.jsonl")
        self.ledger_inst = ledger.HashChainLedger(self.ledger_path)

    def tearDown(self):
        self._tmp.cleanup()

    def test_real_fixture_produces_valid_record(self):
        record = bridge.poll_gho(self.ledger_inst, METRIC, "DEU",
                                 fetch=lambda url: GHO_FIXTURE)
        self.assertEqual(record["status"], "VALID")
        self.assertEqual(record["wert"], 81.0)
        self.assertEqual(record["region"], "DEU")
        self.assertEqual(record["quelle_ts"], "2023-12-31T00:00:00+01:00")
        self.assertEqual(record["quelle"], "who-stats")
        self.assertTrue(record["abruf_ohne_key"])

    def test_record_is_in_hashchain_ledger(self):
        bridge.poll_gho(self.ledger_inst, METRIC, "DEU",
                        fetch=lambda url: GHO_FIXTURE)
        report = ledger.verify_chain(self.ledger_path)
        self.assertTrue(report["chain_valid"])
        self.assertEqual(report["records_checked"], 1)

    def test_fetch_failure_yields_explicit_unknown_record(self):
        def _kaputt(_url):
            raise OSError("netz weg")
        record = bridge.poll_gho(self.ledger_inst, METRIC, "DEU", fetch=_kaputt)
        self.assertEqual(record["status"], "NICHT_GEPRUEFT")
        self.assertIsNone(record["wert"])
        self.assertEqual(record["fehler_status"], "QUARANTINE")

    def test_empty_values_yield_unknown_not_zero(self):
        record = bridge.poll_gho(self.ledger_inst, METRIC, "DEU",
                                 fetch=lambda url: "kein json")
        self.assertEqual(record["status"], "NICHT_GEPRUEFT")
        self.assertIsNone(record["wert"])


class ReuseAndCliTest(unittest.TestCase):
    def test_delegates_to_canonical_poll_once(self):
        source = (Path(__file__).resolve().parents[1] / "controller" / "who_gho_bridge.py").read_text(encoding="utf-8")
        self.assertIn("who_stats_adapter.poll_once", source)
        self.assertNotIn("SensorSpec(", source)
        self.assertNotIn("import hashlib", source)

    def test_self_check_exit_zero_and_no_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv = ["--self-check"]
            out = StringIO()
            with redirect_stdout(out):
                code = bridge.main(argv)
            self.assertEqual(code, 0)
            report = json.loads(out.getvalue())
            self.assertEqual(report["betrieb"], "NICHT_GEPRUEFT")
            self.assertFalse(report["netz_im_selbstcheck"])
            self.assertEqual(report["sex_auswahl"], "SEX_BTSX")
            self.assertEqual(len(list(Path(tmp).iterdir())), 0)

    def test_poll_without_ledger_is_usage_error(self):
        self.assertEqual(bridge.main(["--poll", METRIC]), 1)

    def test_no_action_is_usage_error(self):
        self.assertEqual(bridge.main([]), 1)


if __name__ == "__main__":
    unittest.main()
