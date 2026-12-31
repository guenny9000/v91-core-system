"""
Tests fuer den ENTSO-E-Adapter (Issue #526 Entwurf C, CLAIM != EVIDENCE,
UNKNOWN != PASS). ALLES ohne Netz (injizierter Stub-Fetcher); der reale
urlopen-Pfad wird bewusst NICHT getestet (SCRIPTED != RUNNING,
Tests != Betrieb). Self-contained, keine Dateien ausserhalb
tempfile/eigener Erzeugung (Dauerregel PR #525).
"""
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controller import entsoe_adapter as ent
from controller.ledger import HashChainLedger, verify_chain


def stub_fetch_ok(url, api_key):
    assert "api_key" not in url
    assert api_key == "k-test"
    return json.dumps({"values": {"total_last_mw": 52310.5,
                                  "as_of": "2026-12-31T00:15:00Z"}})


class LedgerBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger = HashChainLedger(
            str(Path(self.tmp.name) / "entsoe_ledger.jsonl"))
        self.addCleanup(self.tmp.cleanup)

    def records(self):
        with open(self.ledger.path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]


class PollValid(LedgerBase):
    def setUp(self):
        super().setUp()
        os.environ["ENTSOE_API_KEY"] = "k-test"
        self.addCleanup(os.environ.pop, "ENTSOE_API_KEY", None)

    def test_valid_wert_wird_geprueft_und_gebuch(self):
        rec = ent.poll_once(
            self.ledger, "total_last_mw", "DE-LU",
            fetch=stub_fetch_ok,
            url_builder=lambda m, r: "https://api.example/%s/%s" % (m, r))
        self.assertEqual(rec["status"], "VALID")
        self.assertTrue(abs(rec["wert"] - 52310.5) < 1e-9)
        self.assertEqual(rec["quelle_ts"], "2026-12-31T00:15:00Z")
        self.assertEqual(len(self.records()), 1)

    def test_anteil_in_grenzen_valid(self):
        def fetch(url, api_key):
            return json.dumps({"values": {
                "erneuerbar_anteil_erzeugung": 0.62,
                "as_of": "2026-12-31T01:00:00Z"}})
        rec = ent.poll_once(
            self.ledger, "erneuerbar_anteil_erzeugung", "DE-LU",
            fetch=fetch,
            url_builder=lambda m, r: "https://api.example/%s/%s" % (m, r))
        self.assertEqual(rec["status"], "VALID")
        self.assertTrue(abs(rec["wert"] - 0.62) < 1e-12)

    def test_anteil_ausserhalb_grenzen_unknown(self):
        def fetch(url, api_key):
            return json.dumps({"values": {
                "erneuerbar_anteil_erzeugung": 1.4}})
        rec = ent.poll_once(
            self.ledger, "erneuerbar_anteil_erzeugung", "DE-LU",
            fetch=fetch, url_builder=lambda m, r: "https://x/%s" % m)
        self.assertEqual(rec["status"], "NICHT_GEPRUEFT")
        self.assertIsNone(rec["wert"])

    def test_nicht_endlich_fail_closed(self):
        def fetch(url, api_key):
            return json.dumps({"values": {"total_last_mw": "nan"}})
        rec = ent.poll_once(
            self.ledger, "total_last_mw", "DE-LU",
            fetch=fetch, url_builder=lambda m, r: "https://x/%s" % m)
        self.assertEqual(rec["status"], "NICHT_GEPRUEFT")
        self.assertIsNone(rec["wert"])

    def test_kette_nach_mehreren_polls_valid(self):
        for _ in range(3):
            ent.poll_once(
                self.ledger, "total_last_mw", "DE-LU",
                fetch=stub_fetch_ok,
                url_builder=lambda m, r: "https://api.example/%s/%s" % (m, r))
        ergebnis = verify_chain(self.ledger.path)
        self.assertTrue(ergebnis["chain_valid"])


class PollUnknown(LedgerBase):
    def test_ohne_api_key_not_configured(self):
        os.environ.pop("ENTSOE_API_KEY", None)
        rec = ent.poll_once(
            self.ledger, "total_last_mw", "DE-LU",
            fetch=stub_fetch_ok,
            url_builder=lambda m, r: "https://api.example/%s" % m)
        self.assertEqual(rec["status"], "NICHT_GEPRUEFT")
        self.assertEqual(rec["fehler_status"], "NOT_CONFIGURED")
        self.assertIn("ENTSOE_API_KEY", rec["grund"])
        self.assertEqual(len(self.records()), 1)

    def test_ohne_fetch_unknown(self):
        os.environ["ENTSOE_API_KEY"] = "k-test"
        self.addCleanup(os.environ.pop, "ENTSOE_API_KEY", None)
        rec = ent.poll_once(self.ledger, "total_last_mw", "DE-LU")
        self.assertEqual(rec["status"], "NICHT_GEPRUEFT")
        self.assertEqual(rec["fehler_status"], "NOT_CONFIGURED")

    def test_fetch_ausnahme_quarantaene(self):
        os.environ["ENTSOE_API_KEY"] = "k-test"
        self.addCleanup(os.environ.pop, "ENTSOE_API_KEY", None)

        def boom(url, api_key):
            raise RuntimeError("netz weg")
        rec = ent.poll_once(
            self.ledger, "total_last_mw", "DE-LU", fetch=boom,
            url_builder=lambda m, r: "https://x/%s" % m)
        self.assertEqual(rec["status"], "NICHT_GEPRUEFT")
        self.assertEqual(rec["fehler_status"], "QUARANTINE")

    def test_3_fehlabrufe_3_unknown_records(self):
        os.environ["ENTSOE_API_KEY"] = "k-test"
        self.addCleanup(os.environ.pop, "ENTSOE_API_KEY", None)

        def boom(url, api_key):
            raise RuntimeError("timeout")
        for _ in range(3):
            ent.poll_once(
                self.ledger, "total_last_mw", "DE-LU", fetch=boom,
                url_builder=lambda m, r: "https://x/%s" % m)
        self.assertEqual(len(self.records()), 3)
        for rec in self.records():
            self.assertEqual(rec["payload"]["status"], "NICHT_GEPRUEFT")
            self.assertIsNone(rec["payload"]["wert"])

    def test_unstrukturierte_antwort_unknown(self):
        os.environ["ENTSOE_API_KEY"] = "k-test"
        self.addCleanup(os.environ.pop, "ENTSOE_API_KEY", None)
        rec = ent.poll_once(
            self.ledger, "total_last_mw", "DE-LU",
            fetch=lambda u, k: "garbage",
            url_builder=lambda m, r: "https://x/%s" % m)
        self.assertEqual(rec["status"], "NICHT_GEPRUEFT")


class Protokoll(LedgerBase):
    def test_unbekannte_metrik_fail_closed(self):
        with self.assertRaises(ValueError):
            ent.poll_once(self.ledger, "gibtsnicht", "DE-LU",
                          fetch=stub_fetch_ok,
                          url_builder=lambda m, r: "https://x")

    def test_leere_region_fail_closed(self):
        with self.assertRaises(ValueError):
            ent.poll_once(self.ledger, "total_last_mw", "  ",
                          fetch=stub_fetch_ok,
                          url_builder=lambda m, r: "https://x")

    def test_sensor_id_namensraum_getrennt_von_iea(self):
        rec = ent._unknown_record("total_last_mw", "DE-LU", "t",
                                  "NOT_CONFIGURED", "sonde")
        self.assertTrue(rec["sensor_id"].startswith("entsoe-transparency:"))
        self.assertNotIn("iea", rec["sensor_id"])

    def test_honesty_limits_nennen_kernregeln(self):
        h = " ".join(ent.HONESTY_LIMITS.split())
        self.assertIn("UNKNOWN != PASS", h)
        self.assertIn("SCRIPTED != RUNNING", h)
        self.assertIn("ENTSOE_API_KEY", h)
        self.assertIn("Token NIE in URLs", h)

    def test_metric_specs_beweisgrenzen(self):
        self.assertEqual(ent.METRIC_SPECS["total_last_mw"].minimum, 0.0)
        self.assertEqual(ent.METRIC_SPECS["total_last_mw"].maximum, 200000.0)
        self.assertEqual(
            ent.METRIC_SPECS["erneuerbar_anteil_erzeugung"].minimum, 0.0)
        self.assertEqual(
            ent.METRIC_SPECS["erneuerbar_anteil_erzeugung"].maximum, 1.0)

    def test_parse_fail_closed(self):
        self.assertEqual(ent.parse_entsoe_payload("x"), {})
        self.assertEqual(ent.parse_entsoe_payload("[1,2]"), {})
        self.assertEqual(ent.parse_entsoe_payload("{}"), {})
        self.assertEqual(
            ent.parse_entsoe_payload(
                "{\"values\": {\"total_last_mw\": 1.0}}"),
            {"total_last_mw": 1.0})

    def test_batch_sequentiell(self):
        os.environ["ENTSOE_API_KEY"] = "k-test"
        self.addCleanup(os.environ.pop, "ENTSOE_API_KEY", None)
        recs = ent.poll_batch(
            self.ledger, ["total_last_mw", "erneuerbar_anteil_erzeugung"],
            "DE-LU", fetch=stub_fetch_ok,
            url_builder=lambda m, r: "https://api.example/%s/%s" % (m, r))
        self.assertEqual(len(recs), 2)
        self.assertEqual(len(self.records()), 2)

    def test_batch_ohne_metrics_fail_closed(self):
        with self.assertRaises(ValueError):
            ent.poll_batch(self.ledger, [], "DE-LU")

    def test_self_check_cli_exit_0(self):
        self.assertEqual(ent.main(["--self-check"]), 0)

    def test_self_check_liefert_unknown_ehrlich(self):
        bericht = ent._self_check()
        self.assertEqual(bericht["mechanismus"], "getestet")
        self.assertEqual(bericht["reale_messungen"], "NICHT_GEPRUEFT")
        self.assertIn("SCRIPTED != RUNNING", bericht["echter_abruf"])


if __name__ == "__main__":
    unittest.main()
