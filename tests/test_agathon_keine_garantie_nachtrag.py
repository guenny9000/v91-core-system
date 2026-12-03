r"""
Tests: docs/agathon-keine-garantie-nachtrag-20261203.md (dritter Nachtrag
der Agathon-Linie, 03.12.2026). Identische Zweit-Weiterleitung des
Fremd-Entwurfs "universeller Erneuerungskreislauf" nachgemessen:
Befund UNVERAENDERT gegenueber der Erst-Vermessung (ERGEBNISZEILE !=
NACHWEIS, Gegen-Evidenz 0.306 Erneuerbaren-Anteil aus dem eigenen
energy-charts-Ledger, EU-Ziellage #716). Deprecation/Entfernung wird
der bestehenden Kanon-Regel zugeordnet (WARNUNG == Dokumentation,
ENTFERNUNG == realer Eingriff, FRIST-TIMER == HINWEIS != BEFEHL,
Entfernung nur MIT BERECHTIGUNG). NEUAUFNAHME verriegelt:
KEINE_GARANTIE (V91 garantiert nichts; "Sicherheit garantieren"
ABGELEHNT; Fail-Closed abgelehnt, kanonisch bleibt NICHT_GEPRUEFT
fuehrt NIEMALS zur blinden Abschaltung; PRUEFEN, MESSEN, VERBESSERN,
EHRLICH BERICHTEN). Ehrlichkeits-Sonden: NACHTRAG != KANON-ERSATZ,
DOKUMENTIERT != IMPLEMENTIERT. Phrasen-Asserts zeilenumbruch-
normalisiert (re.sub \s+). Keine Fiktionszahlen, keine Garantien.
"""
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
NACHTRAG = REPO_ROOT / "docs" / "agathon-keine-garantie-nachtrag-20261203.md"

REFERENZ_DATEIEN = (
    "docs/agathon-verfassungsnachtrag-20261202.md",
    "docs/agathon-erneuerungskreislauf-nachtrag-20261203.md",
    "docs/V91-AGATHON-SYSTEMMANIFEST.md",
    "docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md",
    "docs/V91-ARTIKEL-ERFUELLUNGSSPIEGEL.md",
    "docs/ledgers/energy-charts-pilot-2026-11-29.jsonl",
    "controller/critical_service_gate.py",
    "controller/emergency_supply.py",
)


def _raw():
    return NACHTRAG.read_text(encoding="utf-8")


def _norm():
    return re.sub(r"\s+", " ", _raw())


class AgathonKeineGarantieNachtragTests(unittest.TestCase):

    def test_datei_existiert_ascii_pure(self):
        self.assertTrue(NACHTRAG.is_file())
        text = _raw()
        for zeichen in text:
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII: " + repr(zeichen))

    def test_zweitvermessung_befund_unveraendert(self):
        text = _norm()
        for marker in (
            "ZWITVERMESSUNG: Befund UNVERAENDERT",
            "FREMD-ENTWURF == ANREGUNG != KANON",
            "KEIN Adoptionsbedarf",
            "ERGEBNISZEILE != NACHWEIS",
            "CLAIM != EVIDENCE",
        ):
            self.assertIn(marker, text, marker)

    def test_gegen_evidenz_fiktionszahlen(self):
        text = _norm()
        for marker in (
            "0.306",
            "ANBIETERWERT != EIGENE MESSUNG",
            "Li 50 %/80 %",
            "Co/Cu/Pb/Ni 90 %/95 %",
            "NICHT UEBERNOMMEN",
            "100 % erneuerbare Energien",
        ):
            self.assertIn(marker, text, marker)

    def test_deprecation_entfernung_bereits_kanon(self):
        text = _norm()
        for marker in (
            "BEREITS_KANON",
            "V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md",
            "erst danach MIT BERECHTIGUNG dauerhaft aendern",
            "Deprecation-WARNUNG == zulaessige DOKUMENTATION",
            "ENTFERNUNG == REALER EINGRIEF",
            "ALLOWLIST-PFLICHTIG JE AKTION",
            "ISOLATE_NOT_DESTROY",
            "SPIEGEL != MACHTINSTANZ",
        ):
            self.assertIn(marker, text, marker)

    def test_frist_timer_ist_hinweis(self):
        text = _norm()
        for marker in (
            "FRIST-TIMER == HINWEIS != BEFEHL",
            "KEIN Timer und KEIN Automatismus entfernt",
            "eine Pruefpflicht, keine Loeschung",
        ):
            self.assertIn(marker, text, marker)

    def test_keine_garantie_verriegelt(self):
        text = _norm()
        for marker in (
            "KEINE_GARANTIE",
            "V91 GARANTIERT NICHTS",
            "keine Sicherheit, keine Wirkung, keine Ergebnisse",
            "ZUSAAGEN != ZUSTAENDE",
            "UNSORICHERHEIT_WIRD_BENANNT".replace("_", " WIRD BENANNT") if False else "UNSICHERHEIT WIRD BENANNT",
            "UNKNOWN != PASS",
            "ZAHLEN_BINDEN_NICHT",
        ):
            self.assertIn(marker, text, marker)

    def test_sicherheit_garantieren_abgelehnt(self):
        text = _norm()
        for marker in (
            "Sicherheit garantieren",
            "ABGELEHNT",
            "GEPRUEFTER, laufend VERBESSERTER ZUSTAND",
            "keine zugesicherte Eigenschaft",
        ):
            self.assertIn(marker, text, marker)

    def test_fail_closed_abgelehnt(self):
        text = _norm()
        for marker in (
            "Fail-Closed",
            "NICHT_GEPRUEFT fuehrt NIEMALS zur blinden Abschaltung",
            "Dauerprotokoll-Matrix",
            "PRUEFEN, PROTOKOLLIEREN, BERICHTEN statt SPERREN",
            "critical_service_gate.py",
            "emergency_supply.py",
        ):
            self.assertIn(marker, text, marker)

    def test_kreislauf_ohne_garantie(self):
        text = _norm()
        for marker in (
            "PRUEFEN, MESSEN, VERBESSERN, EHRLICH BERICHTEN",
            "ohne Garantie am Ende, mit Messung am Anfang",
            "WIRKUNG AUSSEN != REGISTRIEREN INNEN",
        ):
            self.assertIn(marker, text, marker)

    def test_grenzen_ehrlich(self):
        text = _norm()
        for marker in (
            "NACHTRAG != KANON-ERSATZ",
            "Sprach- und Berichtsregel, keine neue Mechanik",
            "DOKUMENTIERT != IMPLEMENTIERT",
            "#101/#103, Betreiber",
        ):
            self.assertIn(marker, text, marker)

    def test_unveraenderliche_grenzen_unberuehrt(self):
        text = _norm()
        for marker in (
            "Menschenwuerde",
            "KEINE Gewalt gegen Menschen",
            "Qual-Element NICHT uebersetzt",
        ):
            self.assertIn(marker, text, marker)

    def test_keine_garantien_im_eigenen_text(self):
        text = _norm()
        # Negativsonde generisch: der Nachtrag selbst darf nichts garantieren.
        for verbot in ("garantiert sicher", "100 % sicher", "unfehlbar",
                       "guaranteed", "absolut fehlerfrei"):
            self.assertNotIn(verbot.lower(), text.lower(), verbot)

    def test_referenz_dateien_existieren(self):
        for rel in REFERENZ_DATEIEN:
            self.assertTrue((REPO_ROOT / rel).is_file(), rel)

    def test_linie_verkettet(self):
        text = _norm()
        for marker in (
            "Dritter Nachtrag der Agathon-Linie",
            "docs/agathon-verfassungsnachtrag-20261202.md",
            "docs/agathon-erneuerungskreislauf-nachtrag-20261203.md",
            "KEIN_GARANTIERTER_FORTSCHRITT",
            "Artikel-Erfuellungsspiegel (#722",
        ):
            self.assertIn(marker, text, marker)


if __name__ == "__main__":
    unittest.main()
