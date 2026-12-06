"""Ein-Knoten-Foederations-Drill tests (Issue #103, Betreiber-Freigabe
05.12.2026): real process separation on one host, loopback UDP only.

Honest scope (SYNTHETIC_TEST_DATA, tempfile-only):
- The drill is executed FOR REAL (child process + parent sender + real
  loopback UDP), but with synthetic throwaway keys in a temp directory.
- It proves the one-machine federation CONTRACT, not the two-host
  proof: Issue #103 stays NICHT_GEPRUEFT (PROZESS_TRENNUNG !=
  RECHNER_TRENNUNG).
- Ed25519-dependent tests are gated with skipUnless and are BINDING in
  CI (pattern from PR #746/#760).
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from controller import ein_knoten_foederations_drill as drill

DRILL_FILE = REPO_ROOT / "controller" / "ein_knoten_foederations_drill.py"
DOC_FILE = REPO_ROOT / "docs" / "V91-EIN-KNOTEN-FOEDERATIONS-DRILL-20261205.md"
LEARNBLOCK_FILE = (REPO_ROOT / "docs" /
                   "V91-LERNBLOCK-EIN-KNOTEN-FOEDERATION-20261205.md")


def _has_cryptography() -> bool:
    try:
        import cryptography  # noqa: F401
        return True
    except ImportError:
        return False


class EinKnotenDrillEndToEnd(unittest.TestCase):
    """Full drill via CLI subprocesses; binding in CI."""

    def setUp(self):
        import tempfile
        self._tmp = tempfile.TemporaryDirectory(prefix="v91_drill_")
        self.workdir = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _run_drill(self):
        proc = subprocess.run(
            [sys.executable, str(DRILL_FILE), "--run",
             "--workdir", str(self.workdir),
             "--protocol-out", str(self.workdir / "protokoll.json")],
            capture_output=True, text=True, timeout=120,
            cwd=str(REPO_ROOT))
        return proc

    @unittest.skipUnless(_has_cryptography(), "cryptography required")
    def test_drill_pass_and_protocol(self):
        proc = self._run_drill()
        self.assertEqual(proc.returncode, 0,
                         f"drill failed: {proc.stdout} {proc.stderr}")
        protocol = json.loads(
            (self.workdir / "protokoll.json").read_text(encoding="ascii"))
        self.assertEqual(protocol["schema"], drill.DRILL_SCHEMA)
        self.assertEqual(protocol["befund"], drill.VERDICT_PASS)
        self.assertEqual(protocol["host_anzahl"], 1)
        expected = [
            ("1_seq1_akzeptiert", "ACCEPTED"),
            ("2_replay_abgelehnt", "REJECTED"),
            ("3_manipulation_abgelehnt", "REJECTED"),
            ("4_replay_nach_neustart_abgelehnt", "REJECTED"),
            ("5_seq2_nach_neustart_akzeptiert", "ACCEPTED"),
        ]
        for step, (name, status) in zip(protocol["schritte"], expected):
            self.assertEqual(step["schritt"], name)
            self.assertEqual(step["gemessen"], status)
            self.assertTrue(step["erfuellt"], step)
        self.assertEqual(protocol["zwei_host_nachweis_issue_103"],
                         "NICHT_GEPRUEFT")

    @unittest.skipUnless(_has_cryptography(), "cryptography required")
    def test_quarantine_holds_manipulated_envelope(self):
        proc = self._run_drill()
        self.assertEqual(proc.returncode, 0, proc.stderr)
        ledger_path = self.workdir / "knoten_b_quarantine.jsonl"
        self.assertTrue(ledger_path.exists())
        entries = [json.loads(line) for line in
                   ledger_path.read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        self.assertGreaterEqual(len(entries), 1)
        self.assertTrue(all(e["kind"] == "FEDERATION_QUARANTINE"
                            for e in entries))
        reasons = " ".join(e["reason"] for e in entries)
        self.assertIn("signature verification failed", reasons)


class EinKnotenDrillStatic(unittest.TestCase):
    """Fail-closed and honesty pins without cryptography."""

    def test_fail_closed_without_backend(self):
        code = ("import sys\n"
                "sys.path.insert(0, {root!r})\n"
                "from controller import ein_knoten_foederations_drill as d\n"
                "d._HAS_CRYPTOGRAPHY = False\n"
                "d.Ed25519PrivateKey = None\n"
                "import tempfile, pathlib\n"
                "try:\n"
                "    d.run_drill(pathlib.Path(tempfile.mkdtemp()))\n"
                "except d.DrillError as exc:\n"
                "    print('FAIL_CLOSED')\n"
                "    sys.exit(0)\n"
                "print('BAD: drill ran without backend')\n"
                "sys.exit(1)\n").format(root=str(REPO_ROOT))
        proc = subprocess.run([sys.executable, "-c", code],
                              capture_output=True, text=True, timeout=60,
                              cwd=str(REPO_ROOT))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("FAIL_CLOSED", proc.stdout)

    def test_no_daemon_or_seal_tokens_in_module(self):
        text = DRILL_FILE.read_text(encoding="utf-8")
        for token in ("PERMANENT", "ETERNAL", "IMMUTABLE", "UNBREAKABLE",
                      "while True", "0.0.0.0"):
            self.assertNotIn(token, text)

    def test_loopback_only_constant(self):
        self.assertEqual(drill.LOOPBACK_HOST, "127.0.0.1")

    def test_cli_without_mode_exit_2(self):
        proc = subprocess.run([sys.executable, str(DRILL_FILE)],
                              capture_output=True, text=True, timeout=60,
                              cwd=str(REPO_ROOT))
        self.assertEqual(proc.returncode, 2)

    def test_self_check_never_claims_pass(self):
        proc = subprocess.run(
            [sys.executable, str(DRILL_FILE), "--self-check"],
            capture_output=True, text=True, timeout=60, cwd=str(REPO_ROOT))
        self.assertIn(proc.returncode, (0, 2))
        if proc.returncode == 0:
            self.assertIn("NICHT_GEPRUEFT", proc.stdout)
            self.assertNotIn(drill.VERDICT_PASS, proc.stdout)


class EinKnotenDrillDocs(unittest.TestCase):
    """Documentation pins: release record, runbook, learning block."""

    def test_runbook_exists_and_pins_freigabe(self):
        self.assertTrue(DOC_FILE.exists(), DOC_FILE)
        text = DOC_FILE.read_text(encoding="utf-8")
        for phrase in ("BETREIBER-FREIGABE 05.12.2026",
                       "Rechner reicht",
                       "PROZESS_TRENNUNG != RECHNER_TRENNUNG",
                       "NICHT_GEPRUEFT",
                       "--run"):
            self.assertIn(phrase, text)

    def test_learnblock_exists_and_pins_rules(self):
        self.assertTrue(LEARNBLOCK_FILE.exists(), LEARNBLOCK_FILE)
        text = LEARNBLOCK_FILE.read_text(encoding="utf-8")
        for phrase in ("CLAIM != EVIDENCE",
                       "ein_knoten_foederations_drill",
                       "NICHT_GEPRUEFT",
                       "Issue #103"):
            self.assertIn(phrase, text)

    def test_docs_ascii_pure(self):
        for path in (DOC_FILE, LEARNBLOCK_FILE):
            text = path.read_text(encoding="utf-8")
            non_ascii = [c for c in text if ord(c) > 127]
            self.assertEqual(non_ascii, [], f"non-ascii in {path.name}")


if __name__ == "__main__":
    unittest.main()


class CiDiagnostic(unittest.TestCase):
    """TEMPORARY diagnostic: surfaces the last stderr line of the
    drill subprocess as a pytest annotation (removed after the CI
    import failure is understood; DIAGNOSE != TEST)."""

    def test_diagnostic_subprocess_stderr_tail(self):
        proc = subprocess.run(
            [sys.executable, str(DRILL_FILE), "--self-check"],
            capture_output=True, text=True, timeout=120, cwd=str(REPO_ROOT))
        out = (proc.stdout or "").strip().splitlines()
        err = (proc.stderr or "").strip().splitlines()
        self.fail(f"DIAG rc={proc.returncode} "
                  f"out={out[-1] if out else '-'} "
                  f"err={err[-1] if err else '-'}")
