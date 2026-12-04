#!/usr/bin/env python3
"""Tests fuer die Root-CONTRIBUTING.md (Mitwirk-Regeln, 04.12.2026).

Pins: CONTRIBUTING.md ist VERWEISDATEI (keine zweiten Regeln),
erklaert MITARBEIT = OFFEN (Pruefung != Ausschluss), verweist nur auf
im echten Baum existierende Dateien (AGENTS.md, Intake, Review-Journal,
Extern-Inventar), ist ASCII-pure, verriegelt REUSE_BEFORE_BUILD /
NO_DUPLICATE gegen zweite Prueflogik und die Grenzen
(PRUEFUNG != WIRKUNG, FREIGABE != BERECHTIGUNG, Betreiber-Allowlist).
"""
import pathlib
import re
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
CONTRIBUTING = REPO / "CONTRIBUTING.md"

VERWEIS_ZIELE = (
    "AGENTS.md",
    "controller/contribution_intake.py",
    "controller/contribution_review.py",
    "controller/ledger.py",
    "controller/ledger_lock.py",
    "controller/extern_scan.py",
    "docs/V91-EXTERN-INVENTAR.md",
)


def _text():
    return CONTRIBUTING.read_text(encoding="utf-8")


class ContributingMdTests(unittest.TestCase):
    def test_datei_existiert_am_repo_root(self):
        self.assertTrue(CONTRIBUTING.is_file(), "CONTRIBUTING.md fehlt am Root")

    def test_ascii_pure(self):
        for zeichen in _text():
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII-Zeichen: %r" % zeichen)

    def test_verweisdatei_disziplin(self):
        text = _text()
        self.assertIn("VERWEISDATEI", text)
        self.assertIn("KEINE zweiten Regeln", text)
        self.assertIn("KANON == ABLEITUNG", text)
        self.assertIn("ZWEITE_WAHRHEIT", text)

    def test_mitarbeit_offen_pruefung_kein_ausschluss(self):
        text = _text()
        self.assertIn("MITARBEIT = OFFEN", text)
        self.assertIn("Pruefung ist kein Ausschluss", text)
        self.assertIn("CLAIM != EVIDENCE", text)

    def test_verweise_existieren_im_echten_baum(self):
        text = _text()
        for rel in VERWEIS_ZIELE:
            self.assertTrue((REPO / rel).is_file(),
                            "Verweisziel fehlt: %s" % rel)
            self.assertTrue(rel in text or rel[:-3] in text,
                            "Verweisziel nicht benannt: %s" % rel)

    def test_reuse_und_keine_zweite_prueflogik(self):
        text = _text()
        self.assertIn("REUSE_BEFORE_BUILD", text)
        self.assertIn("NO_DUPLICATE", text)
        self.assertIn("KEINE zweite Prueflogik", text)
        self.assertIn("controller/ledger.py", text)

    def test_einreichweg_und_ci_fail_closed(self):
        text = _text()
        self.assertIn("V91-CONTRIBUTION-1", text)
        self.assertIn("keine", text.lower())
        self.assertIn("fail-closed", text)
        self.assertIn("audit-checks", text)
        self.assertIn("Kein Merge auf rot", text)

    def test_grenzen_verriegelt(self):
        # Umbruch-tolerant (siehe tests/test_agents_md.py).
        flat = " ".join(_text().split())
        self.assertIn("PRUEFUNG != WIRKUNG", flat)
        self.assertIn("FREIGABE != BERECHTIGUNG", flat)
        self.assertIn("KEINE Toetung von Menschen", flat)
        self.assertIn("individuell je Akteur", flat)
        self.assertIn("NICHT_GEWAEHRT", flat)
        self.assertIn("allowlist-pflichtig je Aktion", flat)

    def test_keine_mehrdeutigen_pr_doppelreferenzen(self):
        # Kanon-Disziplin aus tests/test_agents_md.py (REUSE).
        self.assertIsNone(re.search(r"PR\s*#\d+\s*/\s*#\d+", _text()))


if __name__ == "__main__":
    unittest.main()
