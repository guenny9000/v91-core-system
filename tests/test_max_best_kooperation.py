"""
Tests fuer controller/max_best_kooperation.py und
docs/V91-MAX-BEST-KOOPERATIONS-CHECK.md (pinnend).
Verriegelt: sieben Leitsaetze, NICHT_GEPRUEFT statt Raten, PASS nur
mit verified (CLAIM != EVIDENCE), degradation/erzwungene Kooperation
= FAIL, Phantom-Import abgelehnt, REUSE worm_ledger-Kanon,
Verweis auf PR #826 als Zivilisationszyklus-Kanon (KEIN Zweitmonitor),
read-only, fail-closed exit 0/1/3.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from controller import max_best_kooperation as mbk

KOOP = REPO_ROOT / "controller" / "max_best_kooperation.py"
DOC = REPO_ROOT / "docs" / "V91-MAX-BEST-KOOPERATIONS-CHECK.md"


def _aktion(**overrides):
    basis = {
        "aktion": "Aufbau einer gemeinsamen Saatgutbank",
        "eigenstaendigkeit": True,
        "kooperation": True,
        "nichtverschlechterung": True,
        "rueckwaertskompatibilitaet": True,
        "proaktives_mitdenken": True,
        "pruefung": True,
        "lernen": True,
        "verified": True,
        "impact": {"degradation": False, "improvement": True},
    }
    basis.update(overrides)
    return basis


class KooperationTest(unittest.TestCase):
    def test_pass_nur_mit_verified(self):
        ergebnis = mbk.pruefe_aktion(_aktion())
        self.assertEqual(ergebnis["status"], "PASS")
        self.assertEqual(len(ergebnis["leitsaetze"]), 7)
        self.assertEqual(set(ergebnis["leitsaetze"].values()), {"PASS"})

    def test_ohne_verified_nur_warn(self):
        ergebnis = mbk.pruefe_aktion(_aktion(verified=False))
        self.assertEqual(ergebnis["status"], "WARN")

    def test_degradation_ist_fail(self):
        ergebnis = mbk.pruefe_aktion(_aktion(impact={"degradation": True}))
        self.assertEqual(ergebnis["status"], "FAIL")
        self.assertEqual(ergebnis["leitsaetze"]["nichtverschlechterung"], "FAIL")

    def test_erzwungene_kooperation_ist_fail(self):
        ergebnis = mbk.pruefe_aktion(_aktion(kooperation_erzwungen=True))
        self.assertEqual(ergebnis["status"], "FAIL")
        self.assertEqual(ergebnis["leitsaetze"]["kooperation"], "FAIL")

    def test_nicht_rueckwaertskompatibel_ist_warn_kein_pass(self):
        ergebnis = mbk.pruefe_aktion(_aktion(rueckwaertskompatibilitaet=False))
        self.assertIn(ergebnis["status"], ("WARN", "FAIL"))
        self.assertNotEqual(ergebnis["status"], "PASS")

    def test_fehlende_angaben_sind_nicht_geprueft(self):
        ergebnis = mbk.pruefe_aktion({"aktion": "beispiel", "verified": False})
        self.assertEqual(ergebnis["status"], "WARN")
        self.assertEqual(ergebnis["leitsaetze"]["lernen"], "NICHT_GEPRUEFT")
        self.assertTrue(any("NICHT_GEPRUEFT" in b for b in ergebnis["begrundungen"]))

    def test_malformed_fail_closed(self):
        for schrott in ("kein objekt", [], {}):
            with self.assertRaises(mbk.KooperationInputError):
                mbk.pruefe_aktion(schrott)


class RandUndCliTest(unittest.TestCase):
    def test_header_und_read_only(self):
        text = KOOP.read_text(encoding="utf-8")
        flach = re.sub(r"\s+", " ", text)
        for phrase in (
            "V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)",
            "Schöpfung dient dem Erhalt",
            "CLAIM != EVIDENCE",
            "allowlist-pflichtig je Aktion",
        ):
            self.assertIn(phrase, flach)
        for modul in ("socket", "urllib", "requests", "http.client"):
            self.assertNotIn("import %s" % modul, text)

    def test_phantom_import_abgelehnt_und_kanon(self):
        text = KOOP.read_text(encoding="utf-8")
        self.assertNotIn("from immutable_worm_ledger import", text)
        self.assertIn("V91WormLedger", text)
        self.assertIn("NO_DUPLICATE_SYSTEMS", text)

    def test_doku_ascii_und_inhalt(self):
        text = DOC.read_text(encoding="utf-8")
        self.assertEqual(text, text.encode("ascii", "strict").decode("ascii"))
        self.assertLess(len(text.encode("utf-8")), 8192)
        for phrase in (
            "V91-KOOPERATIONS-CHECK.v1",
            "sieben Leitsaetze",
            "NO_DUPLICATE_SYSTEMS",
            "ImmutableWORMLedger",
            "NICHT_GEPRUEFT",
            "CLAIM != EVIDENCE",
            "DETECTION != AUTHORIZATION",
            "SCRIPTED != BETRIEB",
            "PR #826",
            "KEIN_ZWEITKANON",
            "BEISPIEL != BELEGT",
        ):
            self.assertIn(phrase, text)

    def test_cli_self_check_und_fail_closed(self):
        fertig = subprocess.run(
            [sys.executable, str(KOOP), "--self-check"],
            capture_output=True, text=True,
        )
        self.assertEqual(fertig.returncode, 0)
        daten = json.loads(fertig.stdout)
        self.assertEqual(daten["modus"], "read-only")
        self.assertEqual(daten["echte_aktion"], "NICHT_GEPRUEFT")
        fehler = subprocess.run(
            [sys.executable, str(KOOP), "--json", "/dev/null"],
            capture_output=True, text=True,
        )
        self.assertEqual(fehler.returncode, 3)


if __name__ == "__main__":
    unittest.main()
