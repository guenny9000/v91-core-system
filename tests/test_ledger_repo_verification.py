#!/usr/bin/env python3
"""Tests: CI-Verifikation der ECHTEN Repo-Ledger (docs/ledgers).

Anlass (Fremd-Entwurf V91-UAPO V2.1, 04.12.2026): "CI auf
Verifikation umstellen, bevor angehaengt wird". Nachmessung am
Bestand: pilot-c und pilot-e sind bereits CI-gepinnt
(test_ledger_repo_pilot_c/_e), die BEIDEN AKTIVEN Ledger
(energy-charts RESOURCE_DAILY #742, who-gho Pilot) waren NICHT
verifiziert. Kern uebernommen, ehrlich umgesetzt als REUSE:
controller/ledger.py verify_chain bleibt ALLEINVERBINDLICH
(KEINE zweite Prueflogik, NO_DUPLICATE; der Fremd-Entwurf
v91_audit_verify.py wurde NICHT uebernommen: Duplikat mit
Syntax-Fehlern).

Fail-closed-Pins:
- Jede .jsonl in docs/ledgers MUSS in ERWARTETE_LEDGER stehen
  (neue Datei ohne Registrierung = CI rot: LEDGER ohne CI-Evidenz
  ist ausgeschlossen).
- Die aktiven HashChainLedger-Dateien muessen verify_chain-VALID
  sein (KETTE == GUELTIG != WIRKUNG; CI-Check != VOLLZUG).
- pilot-c/pilot-e werden von ihren eigenen Tests verifiziert
  (hier nur Abdeckungs-Pin, keine Doppelpruefung).
"""
import pathlib
import sys
import unittest

REPO = pathlib.Path(__file__).resolve().parents[1]

sys.path.insert(0, str(REPO))
try:
    from controller.ledger import verify_chain
except ImportError:  # Skript-Modus: flat-Pfad wie in test_impact.py
    sys.path.insert(0, str(REPO / "controller"))
    from ledger import verify_chain

LEDGER_DIR = REPO / "docs" / "ledgers"

# Vollstaendige Abdeckungs-Menge (Stand 04.12.2026, am Baum gemessen):
# - energy-charts/who-gho: hier mit verify_chain geprueft
# - pilot-c/pilot-e: geprueft in test_ledger_repo_pilot_c/_e
ERWARTETE_LEDGER = {
    "energy-charts-pilot-2026-11-29.jsonl",
    "pilot-c-ebola-praevention-2026.jsonl",
    "pilot-e-ukraine-friedenssicherung-2026.jsonl",
    "who-gho-pilot-2026-11-29.jsonl",
}

AKTIVE_HASHCHAIN_LEDGER = (
    "energy-charts-pilot-2026-11-29.jsonl",
    "who-gho-pilot-2026-11-29.jsonl",
)


class RepoLedgerVerificationTests(unittest.TestCase):
    def setUp(self):
        if not (REPO / "controller" / "ledger.py").exists():
            self.skipTest("kein echter Baumbestand in dieser Umgebung")

    def test_abdeckung_fail_closed(self):
        """Kein docs/ledgers-Eintrag darf ohne Registrierung liegen."""
        vorhanden = {p.name for p in LEDGER_DIR.glob("*.jsonl")}
        self.assertEqual(set(), vorhanden - ERWARTETE_LEDGER,
                         "unregistrierte Ledger-Datei in docs/ledgers")
        self.assertEqual(set(), ERWARTETE_LEDGER - vorhanden,
                         "registrierte Ledger-Datei fehlt im Baum")

    def test_aktive_ledger_kette_valid(self):
        """Die aktiven Ledger muessen verify_chain-VALID sein."""
        for name in AKTIVE_HASHCHAIN_LEDGER:
            pfad = LEDGER_DIR / name
            report = verify_chain(str(pfad))
            self.assertTrue(report["chain_valid"],
                            "%s: %s" % (name, report["errors"]))
            self.assertGreater(report["records_checked"], 0, name)

    def test_verify_chain_keine_zweite_prueflogik(self):
        """REUSE-Pin: es gibt keinen v91_audit_verify-Doppelgaenger."""
        self.assertFalse((REPO / "v91_audit_verify.py").exists())
        self.assertFalse(
            (REPO / "controller" / "v91_audit_verify.py").exists())


if __name__ == "__main__":
    unittest.main()
