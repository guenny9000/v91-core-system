#!/usr/bin/env python3
"""Tests fuer die Root-AGENTS.md (V91-UAPO-Kern, 04.12.2026).

Pins: AGENTS.md ist VERWEISDATEI (keine zweiten Regeln), referenziert
nur KANON-Dateien, die im echten Baum existieren, ist ASCII-pure,
enthaelt die DAILY-REALITY-CHECK-Fragen und nimmt die 5-Felder-
Netto-Bilanz-Formel des Fremd-Entwurfs NICHT als zweite verbindliche
Regel auf (NO_DUPLICATE; Baseline-Pflicht ist Kanon via #746/#528).
Zusaetzlich uebernommener Kern aus dem Fremd-Entwurf: keine
mehrdeutigen PR-Doppelreferenzen ("PR #NNN / #NNN").
"""
import pathlib
import re
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]
AGENTS = REPO / "AGENTS.md"

KANON_DATEIEN = (
    "docs/V91-VERTRAUENSGRUNDSATZ.md",
    "docs/V91-MAX-BEST-ERNEUERUNGSAUFTRAG-20261204.md",
    "docs/V91-MAX-BEST-DAUERPROTOKOLL.md",
    "docs/V91-MAX-BEST-GELUEBNIS.md",
    "docs/V91-EXTERN-INVENTAR.md",
)


def _text():
    return AGENTS.read_text(encoding="utf-8")


class AgentsMdTests(unittest.TestCase):
    def test_datei_existiert_am_repo_root(self):
        self.assertTrue(AGENTS.is_file(), "AGENTS.md fehlt am Root")

    def test_ascii_pure(self):
        for zeichen in _text():
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII-Zeichen: %r" % zeichen)

    def test_verweisdatei_marker_und_pointer_disziplin(self):
        text = _text()
        self.assertIn("VERWEISDATEI", text)
        self.assertIn("KEINE zweiten Regeln", text)
        self.assertIn("pointer != kanon-ersatz", text)
        self.assertIn("KANON == ABLEITUNG", text)

    def test_daily_reality_check_fragen(self):
        text = _text()
        self.assertIn("Is this really implemented or just described?", text)
        self.assertIn("Who is actually acting?", text)
        self.assertIn("Where is it documented or stored?", text)

    def test_kanon_referenzen_existieren(self):
        for rel in KANON_DATEIEN:
            self.assertTrue((REPO / rel).is_file(),
                            "Kanon-Referenz fehlt: %s" % rel)
            self.assertIn(rel, _text())

    def test_keine_mehrdeutigen_pr_doppelreferenzen(self):
        # Uebernommener Kern aus dem Fremd-Entwurf (ChatGPT-Befund):
        # Muster "PR #733 / #743" sind mehrdeutig und verboten.
        self.assertIsNone(re.search(r"PR\s*#\d+\s*/\s*#\d+", _text()))

    def test_zweitformel_bewusst_nicht_verbindlich(self):
        text = _text()
        self.assertIn("NICHT als zweite", text)
        self.assertIn("ZIEL != MESSUNG", text)

    def test_grenzen_verriegelt(self):
        # Umbruch-tolerant: Zeilenumbrueche im Dokument duerfen
        # einen Pin nicht brechen (nur Whitespace normalisiert).
        flat = " ".join(_text().split())
        self.assertIn("allowlist-pflichtig je Aktion", flat)
        self.assertIn("KEINE Eingriffe in fremde Systeme", flat)
        self.assertIn("KEINE Toetung von Menschen", flat)
        self.assertIn("INDIVIDUELL je Akteur", flat)
        self.assertIn("NICHT_GEWAEHRT", flat)


if __name__ == "__main__":
    unittest.main()
