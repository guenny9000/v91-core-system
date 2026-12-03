r"""
Tests: docs/agathon-erneuerungskreislauf-nachtrag-20261203.md
(Nachtrag zum V91 AGATHON SYSTEMMANIFEST und zum
Wurzeldrache-Dokument, 03.12.2026). Fremdmodell-Entwurf
"universeller Erneuerungskreislauf" nachgemessen gegen Kanon
und Bestandscode: INHALTLICH_KANON wird benannt statt doppelt
gemintet (NO_DUPLICATE), die Nidhoegg-Fundament-Pruefer-Deutung
wird als ungekennzeichnete Zweitdeutung ABGELEHNT (Ebenen-
Trennung BELEGT/DEUTUNG/METAPHER bleibt Pflicht), die Vier-Satz-
Leitlinie wird als ZWEITE_LEITLINIE abgelehnt und nur als
FREMD-MERKFORMEL dokumentiert. NEUAUFNAHMEN verriegelt:
KEIN_GARANTIERTER_FORTSCHRITT (Natur ohne garantierten
Fortschritt, Evolution ohne vorgegebenen Endzustand,
MESSUNG != GARANTIE) und NEU != BESSER (NEUHEIT_IST_KEIN_BEWEIS,
BEWEISLAST bei der Aenderung, REUSE_BEFORE_BUILD in beide
Richtungen). Ehrlichkeits-Sonden: NACHTRAG != KANON-ERSATZ,
KREISLAUF == KONDENSAT != NEUE_REGEL, DOKUMENTIERT !=
IMPLEMENTIERT. Phrasen-Asserts zeilenumbruch-normalisiert
(re.sub \s+). Keine Fiktionszahlen.
"""
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
NACHTRAG = REPO_ROOT / "docs" / "agathon-erneuerungskreislauf-nachtrag-20261203.md"

REFERENZ_DATEIEN = (
    "docs/V91-KOSMOS-WURZELDRACHE.md",
    "docs/V91-AGATHON-SYSTEMMANIFEST.md",
    "docs/agathon-verfassungsnachtrag-20261202.md",
    "MAX-BEST-AGATHON.md",
    "controller/governance_gate.py",
    "controller/max_best_rechner.py",
)


def _raw():
    return NACHTRAG.read_text(encoding="utf-8")


def _norm():
    return re.sub(r"\s+", " ", _raw())


class AgathonErneuerungskreislaufNachtragTests(unittest.TestCase):

    def test_datei_existiert_ascii_pure(self):
        self.assertTrue(NACHTRAG.is_file())
        text = _raw()
        for zeichen in text:
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII: " + repr(zeichen))

    def test_einordnung_verriegelt(self):
        text = _norm()
        for marker in (
            "CLAIM != EVIDENCE",
            "NO_DUPLICATE",
            "FREMD-ENTWURF == ANREGUNG != KANON",
            "NACHMESSUNG: Behauptungen des Fremd-Entwurfs und Befunde",
            "NACHTRAG != KANON-ERSATZ",
        ):
            self.assertIn(marker, text, marker)

    def test_werkzeugkreislauf_zuordnung(self):
        text = _norm()
        for schritt in ("BEWAHREN", "WACHSEN", "PRUEFEN",
                        "VERAENDERN", "REGENERIEREN", "WEITERENTWICKELN"):
            self.assertIn(schritt, text, schritt)
        for marker in (
            "KREISLAUF == KONDENSAT != NEUE_REGEL",
            "MAX-BEST CHANGE SAFETY / HOTFIX-REGEL",
            "Grundversorgung_nachher >= Grundversorgung_vorher",
            "KEIN_BLINDTOOL",
            "REUSE_BEFORE_BUILD",
            "audit-checks/governance-gate/disarmament-tests",
            "WIEDERHERSTELLBARKEITS-CHECKLISTE",
            "Schoepfung dient dem Erhalt, der Regeneration und der Zukunft",
            "Schicht 8 EWIGE VERBESSERUNG",
        ):
            self.assertIn(marker, text, marker)

    def test_kein_garantierter_fortschritt_verriegelt(self):
        text = _norm()
        for marker in (
            "KEIN_GARANTIERTER_FORTSCHRITT",
            "Natur kennt keinen garantierten Fortschritt",
            "Evolution hat keinen vorgegebenen Endzustand",
            "MESSUNG != GARANTIE",
            "WIRKUNG AUSSEN != REGISTRIEREN INNEN",
            "UNKNOWN != PASS",
            "EINGABE != MESSUNG",
            "ZIEL != ERGEBNIS",
            "NORM != IST",
            "aus keinem Weltbild wird ein Zielzwang fuer Menschen abgeleitet",
        ):
            self.assertIn(marker, text, marker)

    def test_neu_ungleich_besser_verriegelt(self):
        text = _norm()
        for marker in (
            "NEU != BESSER",
            "VERKABELT != LEGITIMIERT",
            "NEUHEIT_IST_KEIN_BEWEIS",
            "BEWEISLAST liegt bei der Aenderung",
            "REUSE_BEFORE_BUILD gilt in beide Richtungen",
            "NICHT wegen Neuheit ersetzt",
            "wenn es seine Funktion verloren hat",
            "NICHT was nur alt oder ungewohnt aussieht",
            "NICHT was nur alt oder vertraut ist",
        ):
            self.assertIn(marker, text, marker)

    def test_nidhoegg_deutung_abgelehnt(self):
        text = _norm()
        for marker in (
            "ABGELEHNT als zweite, ungekennzeichnete DEUTUNG",
            "Recycling-Pol des Lebenskreislaufs",
            "Verfall-/Recycling-Instanz",
            "WAECHTERN (Heimdall, Kiraman Katibin, Cherub",
            "DEUTUNG != TEXTBEFUND",
            "BELEGT/DEUTUNG/METAPHER",
            "Ebenen-Trennung",
            "audit-checks, governance-gate, Regel-#138-Append-only-Ledger",
            "verbindliche Dokumente haben Vorrang vor Zusammenfassungen",
        ):
            self.assertIn(marker, text, marker)

    def test_alt_ist_gut_bereits_kanon(self):
        text = _norm()
        for marker in (
            "BEREITS_KANON: VERKABELT != LEGITIMIERT",
            "niemals aus dem Alter oder der Wuerde einer Ueberlieferung",
            "MYTHOS != SPEZIFIKATION",
        ):
            self.assertIn(marker, text, marker)

    def test_zweite_leitlinie_abgelehnt(self):
        text = _norm()
        for marker in (
            "ABGELEHNT als ZWEITE_LEITLINIE",
            "MAX-BEST-AGATHON.md (PR #548)",
            "FREMD-MERKFORMEL",
            "NICHT als zweite Leitlinie aufgenommen",
            "bleibt die verbindliche Leitlinie",
        ):
            self.assertIn(marker, text, marker)

    def test_betreiber_wertsouveraenitaet_bereits_kanon(self):
        text = _norm()
        for marker in (
            "Betreiber-Allowlist je Aktion",
            "FREIGABE != BERECHTIGUNG",
            "Das System entscheidet NICHT ueber Werte",
        ):
            self.assertIn(marker, text, marker)

    def test_grenzen_ehrlich(self):
        text = _norm()
        for marker in (
            "KREISLAUF == KONDENSAT != NEUE_REGEL",
            "DOKUMENTIERT != IMPLEMENTIERT",
            "#101/#103, Betreiber",
        ):
            self.assertIn(marker, text, marker)

    def test_keine_fiktionszahlen(self):
        text = _norm()
        for verbot in ("100 %", "100%", "99,9", "garantiert sicher",
                       "unfehlbar", "vollkommen fehlerfrei",
                       "garantierter Erfolg"):
            self.assertNotIn(verbot.lower(), text.lower(), verbot)

    def test_keine_gewalt_und_keine_neuheitsherrschaft(self):
        text = _norm()
        # Generische Negativsonde: keine Gewaltbeschreibung, keine
        # Durchsetzung gegen Menschen, keine Erfolgsautomatik.
        self.assertNotIn("gewalt gegen menschen", text.lower())
        self.assertNotIn("angriff auf menschen", text.lower())
        self.assertIn("NICHT automatisiert durchgesetzt", text)

    def test_referenz_dateien_existieren(self):
        for rel in REFERENZ_DATEIEN:
            self.assertTrue((REPO_ROOT / rel).is_file(), rel)

    def test_verfassungsnachtrag_verkettung(self):
        text = _norm()
        for marker in (
            "Nachtrag zum V91 AGATHON SYSTEMMANIFEST",
            "docs/V91-KOSMOS-WURZELDRACHE.md",
            "Wurzeldrache-Dokument",
            "Verfassungsnachtrag 02.12.2026",
        ):
            self.assertIn(marker, text, marker)


if __name__ == "__main__":
    unittest.main()
