"""
Tests fuer controller/alsfeld_health_export.py (Alsfeld-Gate #101,
Korrektur 5): die GESAMTE Kette wird geprueft (REUSE:
controller.ledger.verify_chain, keine zweite Wahrheit), Verdict-
Vokabular VERIFIED/EMPTY/CORRUPT/UNKNOWN, fail-closed Exit-Codes,
read-only Garantie (dieses Modul schreibt nie in ein Ledger).
UNKNOWN != PASS, EMPTY != GESUND, HEALTH != BETRIEB.
Alle Dateien liegen ausschliesslich im eigenen tempdir.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller import ledger
from controller import alsfeld_health_export as ahe

NOW = "2026-11-29T19:00:00+00:00"
MODULE_PATH = Path(__file__).resolve().parents[1] / "controller" / "alsfeld_health_export.py"


def write_chain(path: Path, payloads):
    """Baut eine echte Kette mit controller.ledger.compute_hash."""
    prev = ledger.GENESIS
    lines = []
    for seq, payload in enumerate(payloads):
        timestamp = "2026-11-29T1%d:00:00Z" % seq
        digest = ledger.compute_hash(prev, seq, timestamp, payload)
        record = {
            "seq": seq,
            "timestamp": timestamp,
            "prev_hash": prev,
            "payload": payload,
            "hash": digest,
        }
        lines.append(json.dumps(record, sort_keys=True))
        prev = digest
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class ChainFixtureTestBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self._tmp.name)
        self.ledger_file = self.tmp_path / "messreihe.jsonl"

    def tearDown(self):
        self._tmp.cleanup()


class VerdictTest(ChainFixtureTestBase):
    def test_verified_chain(self):
        write_chain(self.ledger_file, [{"watt": 10}, {"watt": 20}])
        report = ahe.export(str(self.ledger_file), now=NOW)
        self.assertEqual(report["verdict"], ahe.VERDICT_VERIFIED)
        self.assertEqual(report["records_checked"], 2)
        self.assertTrue(report["chain_valid"])
        self.assertEqual(report["errors"], [])
        self.assertEqual(ahe.EXIT_BY_VERDICT[report["verdict"]], 0)

    def test_empty_file_is_not_healthy(self):
        self.ledger_file.write_text("", encoding="utf-8")
        report = ahe.export(str(self.ledger_file), now=NOW)
        self.assertEqual(report["verdict"], ahe.VERDICT_EMPTY)
        self.assertEqual(report["records_checked"], 0)
        self.assertEqual(ahe.EXIT_BY_VERDICT[report["verdict"]], 0)

    def test_missing_file_is_unknown_not_pass(self):
        report = ahe.export(str(self.tmp_path / "fehlt.jsonl"), now=NOW)
        self.assertEqual(report["verdict"], ahe.VERDICT_UNKNOWN)
        self.assertIsNone(report["chain_valid"])
        self.assertEqual(report["errors"], ["LEDGER_FILE_MISSING"])
        self.assertEqual(ahe.EXIT_BY_VERDICT[report["verdict"]], 4)

    def test_tampered_payload_is_corrupt(self):
        write_chain(self.ledger_file, [{"watt": 10}, {"watt": 20}])
        lines = self.ledger_file.read_text(encoding="utf-8").splitlines()
        record = json.loads(lines[1])
        record["payload"]["watt"] = 999  # Hash NICHT neu gerechnet
        lines[1] = json.dumps(record, sort_keys=True)
        self.ledger_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        report = ahe.export(str(self.ledger_file), now=NOW)
        self.assertEqual(report["verdict"], ahe.VERDICT_CORRUPT)
        self.assertFalse(report["chain_valid"])
        self.assertTrue(any("HASH_MISMATCH" in e for e in report["errors"]))
        self.assertEqual(ahe.EXIT_BY_VERDICT[report["verdict"]], 3)

    def test_malformed_line_is_corrupt(self):
        write_chain(self.ledger_file, [{"watt": 10}])
        with open(self.ledger_file, "a", encoding="utf-8") as fh:
            fh.write("kein-json\n")
        report = ahe.export(str(self.ledger_file), now=NOW)
        self.assertEqual(report["verdict"], ahe.VERDICT_CORRUPT)
        self.assertTrue(any("MALFORMED" in e for e in report["errors"]))

    def test_seq_mismatch_is_corrupt(self):
        write_chain(self.ledger_file, [{"watt": 10}, {"watt": 20}])
        lines = self.ledger_file.read_text(encoding="utf-8").splitlines()
        record = json.loads(lines[1])
        record["seq"] = 7
        lines[1] = json.dumps(record, sort_keys=True)
        self.ledger_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        report = ahe.export(str(self.ledger_file), now=NOW)
        self.assertTrue(any("SEQ_MISMATCH" in e for e in report["errors"]))

    def test_now_is_injected_not_hidden(self):
        write_chain(self.ledger_file, [{"watt": 10}])
        report = ahe.export(str(self.ledger_file), now=NOW)
        self.assertEqual(report["checked_at"], NOW)


class ReuseAndSafetyPinTest(unittest.TestCase):
    def test_delegates_to_canonical_verify_chain(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        self.assertIn("ledger.verify_chain", source)
        self.assertNotIn("import hashlib", source)

    def test_module_never_opens_ledgers_for_writing(self):
        source = MODULE_PATH.read_text(encoding="utf-8")
        self.assertNotIn('open(', source)

    def test_empty_path_argument_fails_closed(self):
        with self.assertRaises(ValueError):
            ahe.export("", now=NOW)


class CliTest(ChainFixtureTestBase):
    def _run_cli(self, argv):
        captured = []
        original = sys.stdout
        class _Capture:
            def write(self, text):
                captured.append(text)
                return len(text)
            def flush(self):
                pass
        sys.stdout = _Capture()
        try:
            code = ahe.main(argv)
        finally:
            sys.stdout = original
        return code, "".join(captured)

    def test_cli_verified_exit_zero_and_schema(self):
        write_chain(self.ledger_file, [{"watt": 10}])
        code, out = self._run_cli(["--ledger", str(self.ledger_file)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["schema"], ahe.SCHEMA)

    def test_cli_corrupt_exit_three(self):
        self.ledger_file.write_text("muell\n", encoding="utf-8")
        code, _out = self._run_cli(["--ledger", str(self.ledger_file)])
        self.assertEqual(code, 3)

    def test_cli_unknown_exit_four(self):
        code, _out = self._run_cli(["--ledger", str(self.tmp_path / "fehlt.jsonl")])
        self.assertEqual(code, 4)

    def test_cli_requires_ledger_argument(self):
        with self.assertRaises(SystemExit) as ctx:
            ahe.main([])
        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
