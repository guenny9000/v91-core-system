"""Pinnende Tests fuer das Deployment-Rezept (Issue #899-Rest, nur-lesend)."""
from __future__ import annotations

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "V91-DEESKALATION-DEPLOYMENT-REZEPT-2026-12-30.md"

REFERENZIERTE_MODULE = [
    "controller/deeskalation_kommunikation.py",
    "controller/deeskalation_muster.py",
    "controller/deeskalation_fundstellen.py",
    "controller/v91_cli.py",
]

REQUIRED_HEADER_LINE = "V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)"


class TestDeploymentRezept(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")

    def test_doku_existiert_und_ist_klein(self):
        self.assertTrue(DOC.exists())
        self.assertLess(DOC.stat().st_size, 8192)

    def test_doku_ascii_pure(self):
        self.text.encode("ascii")

    def test_kein_deployed_oder_wirkungsanspruch(self):
        # Rezept darf nicht selbst als installiert/wirkend behauptet werden:
        # jedes DEPLOYED-Vorkommen muss auf derselben Zeile verneint sein.
        self.assertIn("REZEPT != DEPLOYED", self.text)
        self.assertIn("DEPLOYED und reale Wirkung NICHT_GEPRUEFT", self.text)
        self.assertIn("NICHT_GEPRUEFT", self.text)
        for line in self.text.splitlines():
            if "DEPLOYED" in line:
                self.assertTrue(
                    "!=" in line or "NICHT_GEPRUEFT" in line,
                    f"unverneintes DEPLOYED: {line}",
                )

    def test_schritte_und_exitcodes_dokumentiert(self):
        for needle in (
            "deeskalation-check --antrag",
            "--muster-detektor",
            "Exit 0",
            "Exit 1",
            "Exit 2",
            "WEITERLEITEN_AN_MENSCH",
            "Rollback",
            "WIRKUNG UNKNOWN",
        ):
            self.assertIn(needle, self.text)

    def test_referenzierte_module_existieren_mit_header(self):
        for rel in REFERENZIERTE_MODULE:
            with self.subTest(modul=rel):
                p = ROOT / rel
                self.assertTrue(p.exists(), rel)
                head = "\n".join(p.read_text(encoding="utf-8").splitlines()[:15])
                self.assertIn(REQUIRED_HEADER_LINE, head)

    def test_cli_schalter_existiert_im_bestand(self):
        cli = (ROOT / "controller" / "v91_cli.py").read_text(encoding="utf-8")
        self.assertIn("deeskalation-check", cli)
        self.assertIn("--muster-detektor", cli)

    def test_kein_verbotener_dauerbetrieb(self):
        self.assertIn("KEIN Dauerbetrieb/Daemon", self.text)
        self.assertNotIn("systemd", self.text.lower())


if __name__ == "__main__":
    unittest.main()
