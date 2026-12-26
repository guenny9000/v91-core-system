#!/usr/bin/env python3
"""Tests fuer controller/extern_scan (EXTERN-AUS-Inventur, 04.12.2026).

Fail-closed-Pins: eine NICHT_REGISTRIERTE Netz-Rufstelle faellt den
Scan; eine veraltete Registrierung faellt ihn ebenfalls; der Scan
selbst ist von der Inventur ausgenommen (Literal-Konstanten);
tests/ und examples/ sind ausgeschlossen (je-Modul-Netz-Tests bzw.
NUR_BEISPIEL). SCAN != ABSCHALTUNG, REGISTRIERT != LEGITIMIERT.
SYNTHETIC_TEST_DATA: alle Baeume sind tempfile-only, kein Netz,
kein Zugriff auf Repositories.
"""
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller.extern_scan import (
    NETZ_PRIMITIVE,
    scan_exit_code,
    scan_tree,
)

REPO = pathlib.Path(__file__).resolve().parents[1]


def _schreibe(root, rel, text):
    pfad = root / rel
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_text(text, encoding="utf-8")
    return pfad


class ExternScanTests(unittest.TestCase):
    def test_sauberer_baum_ohne_fund(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _schreibe(root, "controller/plain.py", "x = 1\n")
            report = scan_tree(root, registry={})
            self.assertEqual(0, len(report["findings"]))
            self.assertEqual(0, scan_exit_code(report))
            self.assertEqual(1, report["registrierte_aktiv"])
            self.assertEqual(0, report["registrierte_aktiv"])

    def test_nicht_registrierte_rufstelle_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _schreibe(root, "controller/neu.py",
                      "import urllib.request\n")
            report = scan_tree(root, registry={})
            self.assertEqual(1, len(report["findings"]))
            self.assertEqual("NICHT_REGISTRIERT",
                             report["findings"][0]["status"])
            self.assertEqual(1, scan_exit_code(report))
            self.assertEqual(0, report["registrierte_aktiv"])
            self.assertEqual(0, report["registrierte_aktiv"])

    def test_registrierte_rufstelle_erlaubt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _schreibe(root, "controller/iea_stats_adapter.py",
                      "from urllib.request import urlopen\n")
            report = scan_tree(
                root,
                registry={"controller/iea_stats_adapter.py":
                          "OPT_IN_ENV_KEY"})
            self.assertEqual(0, len(report["findings"]))
            self.assertEqual(0, scan_exit_code(report))

    def test_veraltete_registrierung_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _schreibe(root, "controller/plain.py", "x = 1\n")
            report = scan_tree(
                root, registry={"controller/plain.py": "OPT_IN_ALT"})
            self.assertEqual(1, len(report["findings"]))
            self.assertEqual("REGISTRIERUNG_VERALTET",
                             report["findings"][0]["status"])
            self.assertEqual(1, scan_exit_code(report))

    def test_tests_und_examples_ausgeschlossen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            _schreibe(root, "tests/test_fake.py", "import socket\n")
            _schreibe(root, "examples/demo.py", "import socket\n")
            report = scan_tree(root, registry={})
            self.assertEqual(0, len(report["findings"]))

    def test_scan_selbst_ausgenommen(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            # Literale wie der echte Scan sie enthaelt (kein Lesen
            # ausserhalb von tempfile/eigener Erzeugung, Dauerregel
            # aus #524):
            _schreibe(root, "controller/extern_scan.py",
                      'NETZ_PRIMITIVE = ("urllib.request", "import socket")\n')
            report = scan_tree(root, registry={})
            nicht_registriert = [f for f in report["findings"]
                                 if f["status"] == "NICHT_REGISTRIERT"]
            self.assertEqual(0, len(nicht_registriert))

    def test_primitive_wirklich_im_suchmuster(self):
        for prim in ("urllib.request", "urlopen(", "import socket",
                     "http.server", "http.client"):
            self.assertIn(prim, NETZ_PRIMITIVE)

    def test_ungueltiger_pfad_exit_2(self):
        report = scan_tree(pathlib.Path("/gibt/es/nicht"))
        self.assertIn("error", report)
        self.assertEqual(2, scan_exit_code(report))


class ExternScanRealTreeTests(unittest.TestCase):
    """CI-Evidenz am echten Baum (lokal automatisch uebersprungen,
    wenn der Baum nicht liegt): Registry muss den Bestand decken."""

    def test_real_tree_lint_clean(self):
        if not (REPO / "docs" / "V91-ARCHITEKTUR-INDEX.md").exists():
            self.skipTest("kein echter Baumbestand in dieser Umgebung")
        report = scan_tree(REPO)
        self.assertEqual(0, len(report["findings"]), str(report))
        self.assertGreater(report["checked_files"], 20)


if __name__ == "__main__":
    unittest.main()
