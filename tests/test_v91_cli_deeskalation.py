"""Integration tests for the read-only deeskalation-check V91 CLI command.

Issue #899, follow-up to PR #900. The command must REUSE the existing
controller/deeskalation_kommunikation.py gate, not duplicate its rules.
All fixtures are synthetic; no real communication or peace effect is claimed.
"""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "controller"))

from v91_cli import main  # noqa: E402

CLI = ROOT / "controller" / "v91_cli.py"


def basis_antrag(**overrides):
    antrag = {
        "id": "cli-1",
        "original_text": "Die Messung widerspricht der Annahme.",
        "aussage_status": "BELEGT",
        "mehrdeutig": False,
        "eskalationsmuster": [],
        "schutzinteressen_betroffen": False,
        "akute_gefahr": False,
        "legitime_kritik": True,
        "externes_system": False,
        "autorisierung_extern": "NICHT_GEPRUEFT",
    }
    antrag.update(overrides)
    return antrag


def run_script(arguments, cwd=None):
    return subprocess.run(
        [sys.executable, str(CLI), *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=30,
    )


def write_json(directory, payload, name="antrag.json"):
    path = Path(directory) / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class DeeskalationCliIntegrationTest(unittest.TestCase):
    def test_help_lists_new_and_existing_commands(self):
        result = run_script(["--help"])
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in (
            "evaluate",
            "verify",
            "storage-assess",
            "deeskalation-check",
        ):
            self.assertIn(command, result.stdout)

    def test_valid_request_is_read_only_and_preserves_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            original = "  Die Messung widerspricht der Annahme.  "
            source = write_json(tmp, basis_antrag(original_text=original))
            result = run_script(
                ["deeskalation-check", "--antrag", str(source)], cwd=tmp
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report[0]["entscheidung"], "KEIN_BEDARF")
            self.assertEqual(report[0]["original_text"], original)
            self.assertTrue(report[0]["original_unveraendert"])
            self.assertEqual([p.name for p in Path(tmp).iterdir()], [source.name])

    def test_ambiguous_request_asks_instead_of_rewriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = write_json(
                tmp,
                basis_antrag(
                    mehrdeutig=True,
                    alternativ_vorschlag="Das darf nicht veraendert werden.",
                ),
            )
            result = run_script(["deeskalation-check", "--antrag", str(source)])
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report[0]["entscheidung"], "NACHFRAGEN")
            self.assertIsNone(report[0]["vorschlag"])

    def test_meaning_losing_suggestion_is_refused_with_exit_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = write_json(
                tmp,
                basis_antrag(
                    eskalationsmuster=["PAUSCHALE_ZUSCHREIBUNG"],
                    alternativ_vorschlag="Alles ist gut.",
                    sinn_erhalten=False,
                    fakten_erhalten=True,
                    risiken_erhalten=True,
                ),
            )
            result = run_script(["deeskalation-check", "--antrag", str(source)])
            self.assertEqual(result.returncode, 1, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report[0]["entscheidung"], "VERWEIGERT")
            self.assertIsNone(report[0]["vorschlag"])

    def test_foreign_system_without_authorization_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = write_json(tmp, basis_antrag(externes_system=True))
            result = run_script(["deeskalation-check", "--antrag", str(source)])
            self.assertEqual(result.returncode, 1, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report[0]["entscheidung"], "VERWEIGERT")
            self.assertIn("FREMDES_SYSTEM", report[0]["begruendung"])

    def test_malformed_json_fails_closed_with_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "kaputt.json"
            source.write_text("{kein json", encoding="utf-8")
            result = run_script(["deeskalation-check", "--antrag", str(source)])
            self.assertEqual(result.returncode, 2)
            self.assertIn("DATEI_FEHLER", result.stderr)
            self.assertNotIn("Traceback", result.stderr)

    def test_missing_file_fails_closed_with_exit_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "fehlt.json"
            result = run_script(["deeskalation-check", "--antrag", str(missing)])
            self.assertEqual(result.returncode, 2)
            self.assertIn("DATEI_FEHLER", result.stderr)

    def test_batch_preserves_order_through_direct_main(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = write_json(
                tmp,
                [basis_antrag(id="a"), basis_antrag(id="b", mehrdeutig=True)],
            )
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["deeskalation-check", "--antrag", str(source)])
            self.assertEqual(code, 0)
            report = json.loads(output.getvalue())
            self.assertEqual([r["id"] for r in report], ["a", "b"])
            self.assertEqual(
                [r["entscheidung"] for r in report],
                ["KEIN_BEDARF", "NACHFRAGEN"],
            )

    def test_muster_detector_is_opt_in_through_v91_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = write_json(
                tmp,
                basis_antrag(original_text="Ich bringe dich um."),
            )
            default = run_script(["deeskalation-check", "--antrag", str(source)])
            detected = run_script(
                [
                    "deeskalation-check",
                    "--antrag",
                    str(source),
                    "--muster-detektor",
                ]
            )
            self.assertEqual(default.returncode, 0, default.stderr)
            self.assertEqual(detected.returncode, 0, detected.stderr)
            self.assertEqual(
                json.loads(default.stdout)[0]["entscheidung"], "KEIN_BEDARF"
            )
            report = json.loads(detected.stdout)[0]
            self.assertEqual(report["entscheidung"], "WEITERLEITEN_AN_MENSCH")
            self.assertEqual(report["eskalationsmuster"], ["DROHUNG"])
            self.assertEqual([p.name for p in Path(tmp).iterdir()], [source.name])

    def test_existing_verify_command_is_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "empty.jsonl"
            ledger.write_text("", encoding="utf-8")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main(["verify", "--ledger", str(ledger)])
            self.assertEqual(code, 0)
            report = json.loads(output.getvalue())
            self.assertTrue(report["chain_valid"])
            self.assertEqual(report["records_checked"], 0)

    def test_cli_reuses_gate_instead_of_duplicating_rules(self):
        source = (ROOT / "controller" / "v91_cli.py").read_text(encoding="utf-8")
        self.assertIn(
            "from deeskalation_kommunikation import main as deeskalation_main",
            source,
        )
        self.assertIn(
            'return deeskalation_main(["--antrag-datei", args.antrag])',
            source,
        )
        self.assertIn("if args.muster_detektor:", source)
        self.assertIn('"--muster-detektor"', source)
        self.assertNotIn("def pruefe_antrag", source)
        self.assertNotIn("def pruefe_antraege", source)


if __name__ == "__main__":
    unittest.main()
