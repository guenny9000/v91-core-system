import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from control.v91_system_verifier import V91SystemVerifier
from mesh.v91_cross_runtime_bridge import V91CrossRuntimeBridge


class VerifierUnknownTests(unittest.TestCase):
    def _verifier(self, root: Path) -> V91SystemVerifier:
        verifier = V91SystemVerifier()
        verifier.ledger_path = root / "ledger"
        verifier.dashboard_path = root / "dashboard.json"
        verifier.report_path = root / "report.log"
        return verifier

    def test_missing_ledger_is_critical_not_nominal(self):
        with TemporaryDirectory() as tmp:
            verifier = self._verifier(Path(tmp))
            self.assertFalse(verifier.run_full_verification())
            self.assertEqual(verifier.last_report["global_status"], "CRITICAL")
            self.assertEqual(verifier.last_report["subsystem_checks"]["ledger"], "MISSING")
            self.assertFalse(verifier.last_report["limits"]["worm_claimed"])

    def test_existing_ledger_without_byte_check_is_not_intact(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            verifier = self._verifier(root)
            verifier.ledger_path.write_text("not-a-verified-chain\n", encoding="utf-8")
            dashboard = {"node_status": "NOMINAL"}
            verifier.dashboard_path.write_text(json.dumps(dashboard), encoding="utf-8")
            self.assertFalse(verifier.run_full_verification())
            report = verifier.last_report
            self.assertEqual(report["subsystem_checks"]["ledger"], "PRESENT_UNVERIFIED")
            self.assertEqual(report["global_status"], "UNVERIFIED")
            self.assertNotEqual(report["global_status"], "NOMINAL")

    def test_unknown_dashboard_status_is_not_nominal(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            verifier = self._verifier(root)
            verifier.ledger_path.write_text("x\n", encoding="utf-8")
            verifier.dashboard_path.write_text(json.dumps({"node_status": "UNKNOWN"}), encoding="utf-8")
            self.assertFalse(verifier.run_full_verification())
            self.assertEqual(verifier.last_report["subsystem_checks"]["ram_dashboard"], "UNKNOWN")
            self.assertNotEqual(verifier.last_report["global_status"], "NOMINAL")


class RuntimeProbeTests(unittest.TestCase):
    def test_docker_failure_is_unknown_not_an_empty_healthy_list(self):
        bridge = V91CrossRuntimeBridge()
        with patch("mesh.v91_cross_runtime_bridge.subprocess.run", side_effect=OSError("docker missing")):
            result = bridge._list_docker_containers()
        self.assertEqual(result["status"], "UNKNOWN")
        self.assertIsNone(result["containers"])

    def test_docker_success_with_no_rows_is_observed_empty(self):
        bridge = V91CrossRuntimeBridge()

        class Completed:
            stdout = ""

        with patch("mesh.v91_cross_runtime_bridge.subprocess.run", return_value=Completed()):
            result = bridge._list_docker_containers()
        self.assertEqual(result["status"], "OBSERVED")
        self.assertEqual(result["containers"], [])

    def test_ollama_non_200_is_unknown(self):
        bridge = V91CrossRuntimeBridge()

        class Response:
            status = 503

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb):
                return False

            def read(self):
                return b"{}"

        with patch("mesh.v91_cross_runtime_bridge.urllib.request.urlopen", return_value=Response()):
            result = bridge._query_ollama()
        self.assertEqual(result["status"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
