r"""
Tests: docs/agathon-verfassungsnachtrag-20261202.md (Nachtrag zum
V91 AGATHON SYSTEMMANIFEST, 02.12.2026). Fremdmodell-Entwurf
"V91-Agathon-Verfassung" nachgemessen gegen Kanon und Bestandscode:
BEREITS_KANON wird benannt statt doppelt gemintet (NO_DUPLICATE),
regelwidrige Fremd-Vorschlaege werden ABGELEHNT (KEIN zweiter
Rechner, KEINE_DOPPELVERFASSUNG, KEIN zweites Containmentsystem),
und drei echte Ergaenzungen werden verriegelt: SELBSTBEGRENZUNG
(SELBSTERHALTUNG != SELBSTZWECK, geordneter Stopp immer moeglich),
WIEDERHERSTELLBARKEITS-CHECKLISTE (Sicherung, Rueckfall, Schutz
unbeteiligter Systeme, dokumentierte Verantwortlichkeit) und
NORMEN-BRUECKE (UNESCO-KI-Ethik-Empfehlung 2021, UN-Leitprinzipien
2011) mit ZITAT != GELTUNG. Ehrlichkeits-Sonden: NACHTRAG !=
KANON-ERSATZ, BRUECKE != IMPLEMENTIERUNG, DOKUMENTIERT !=
IMPLEMENTIERT. Phrasen-Asserts pruefen zeilenumbruch-normalisiert
(re.sub \s+). Keine Fiktionszahlen.
"""
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
NACHTRAG = REPO_ROOT / "docs" / "agathon-verfassungsnachtrag-20261202.md"
MANIFEST = REPO_ROOT / "docs" / "V91-AGATHON-SYSTEMMANIFEST.md"

REFERENZ_DATEIEN = (
    "controller/agent_quorum.py",
    "controller/watcher_registry.py",
    "controller/max_best_rechner.py",
    "controller/governance_gate.py",
    "controller/person_dignity_gate.py",
    "controller/critical_service_gate.py",
    "controller/emergency_supply.py",
    "controller/ledger_recovery.py",
    "docs/V91-FORMELN.md",
    "docs/V91-MAX-BEST-DAUERPROTOKOLL.md",
)


def _raw():
    return NACHTRAG.read_text(encoding="utf-8")


def _norm():
    return re.sub(r"\s+", " ", _raw())


class AgathonVerfassungsnachtragTests(unittest.TestCase):

    def test_datei_existiert_ascii_pure(self):
        self.assertTrue(NACHTRAG.is_file())
        text = _raw()
        for zeichen in text:
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII: " + repr(zeichen))

    def test_nachmessung_verriegelt(self):
        text = _norm()
        for marker in (
            "CLAIM != EVIDENCE",
            "NO_DUPLICATE",
            "FREMD-ENTWURF == ANREGUNG != KANON",
            "NACHMESSUNG: Behauptungen des Fremd-Entwurfs und Befunde",
            "BEREITS_KANON",
            "BEREITS_IMPLEMENTIERT",
            "ABGELEHNT",
        ):
            self.assertIn(marker, text, marker)

    def test_kein_zweiter_rechner(self):
        text = _norm()
        for marker in (
            "KEIN zweiter Rechner",
            "ALLEINVERBINDLICH",
            "controller/max_best_rechner.py",
            "docs/V91-FORMELN.md",
            "KEINE zweite Vergleichsrechnung",
            "KANON == ABLEITUNG != ZWEITE_WAHRHEIT",
        ):
            self.assertIn(marker, text, marker)
        self.assertIn("#550-Regel", text)

    def test_keine_doppelverfassung(self):
        text = _norm()
        for marker in (
            "KEINE_DOPPELVERFASSUNG",
            "V163.0.0",
            "#652",
        ):
            self.assertIn(marker, text, marker)

    def test_selbstbegrenzung_verriegelt(self):
        text = _norm()
        for marker in (
            "SELBSTBEGRENZUNG",
            "SELBSTERHALTUNG != SELBSTZWECK",
            "zum SELBSTZWECK",
            "WIRKUNG AUSSEN != REGISTRIEREN INNEN",
            "KEINE Ressourcenakquise, KEINE Replikation und KEINE "
            "Ausweitung von Zustaendigkeiten ohne Betreiber-Allowlist",
            "KEIN System darf sich dem vom Betreiber angeordneten "
            "Stopp oder Rueckbau widersetzen",
            "KEINE neue Komponente",
        ):
            self.assertIn(marker, text, marker)

    def test_wiederherstellbarkeit_checkliste_verriegelt(self):
        text = _norm()
        for marker in (
            "WIEDERHERSTELLBARKEITS-CHECKLISTE",
            "SICHERUNG: Ausgangszustand",
            "RUECKFALL: ein gepruefter Rueckfallpfad",
            "SCHUTZ UNBETEILIGTER",
            "VERANTWORTLICHKEIT: Zustaendigkeit und Freigabe",
            "NICHT_GEPRUEFT fuehrt NIEMALS zur blinden Abschaltung",
            "controller/ledger_recovery.py",
            "controller/critical_service_gate.py",
            "controller/emergency_supply.py",
            "Grundversorgung_nachher >= Grundversorgung_vorher",
        ):
            self.assertIn(marker, text, marker)

    def test_normen_bruecke_unesco(self):
        text = _norm()
        for marker in (
            "UNESCO Recommendation on the Ethics of Artificial Intelligence",
            "23.11.2021",
            "41. Generalversammlung",
            "193 Mitgliedstaaten stimmten zu",
            "EMPFEHLUNG != VERTRAG",
            "Proportionality and do no harm",
            "Menschenwuerde und Menschenrechte achten und foerdern",
            "Vielfalt und Inklusion",
            "Bluehen von Umwelt und Oekosystemen",
        ):
            self.assertIn(marker, text, marker)

    def test_normen_bruecke_ungp(self):
        text = _norm()
        for marker in (
            "UN Guiding Principles on Business and Human Rights",
            "2011",
            "HR/PUB/11/04",
            "Protect, Respect and Remedy",
            "Abhilfe fuer Betroffene",
        ):
            self.assertIn(marker, text, marker)

    def test_zitat_ungleich_geltung(self):
        text = _norm()
        for marker in (
            "NORMATIVE REFERENZ",
            "ZITAT != GELTUNG",
            "KEINE Rechte, KEINE Pflichten und KEINE zusaetzlichen "
            "Befugnisse",
            "redaktionell geprueft, nicht automatisiert verifiziert",
        ):
            self.assertIn(marker, text, marker)

    def test_deckung_verweist_auf_kanon_bausteine(self):
        text = _norm()
        for marker in (
            "controller/person_dignity_gate.py",
            "controller/agent_quorum.py",
            "controller/watcher_registry.py",
            "ALLOWLIST je Aktion",
            "FREIGABE != BERECHTIGUNG",
            "PROZESSE, niemals Menschen",
            "verhaeltnismaessig, rechtmaessig und moeglichst reversibel",
        ):
            self.assertIn(marker, text, marker)

    def test_grenzen_ehrlich(self):
        text = _norm()
        for marker in (
            "NACHTRAG != KANON-ERSATZ",
            "BRUECKE != IMPLEMENTIERUNG",
            "DOKUMENTIERT != IMPLEMENTIERT",
            "#101/#103, Betreiber",
        ):
            self.assertIn(marker, text, marker)

    def test_keine_fiktionszahlen(self):
        text = _norm()
        for verbot in ("100 %", "100%", "99,9", "garantiert sicher",
                       "unfehlbar", "vollkommen fehlerfrei"):
            self.assertNotIn(verbot.lower(), text.lower(), verbot)

    def test_kein_gewalt_und_kein_qual(self):
        text = _norm()
        # Generische Negativsonde: der Nachtrag darf keine
        # Gewaltanwendung gegen Menschen beschreiben oder fordern.
        self.assertIn("KEINE Gewalt", text)
        self.assertIn("niemals Menschen", text)
        for verbot in ("toetungsliste", "angriff auf menschen",
                       "gewalt gegen menschen fordern"):
            self.assertNotIn(verbot, text.lower(), verbot)

    def test_verhaeltnismaessigkeit_bereits_kanon(self):
        text = _norm()
        self.assertIn("BEREITS_KANON (Manifest-Leitsatz", text)

    def test_referenz_dateien_existieren(self):
        for rel in REFERENZ_DATEIEN:
            self.assertTrue((REPO_ROOT / rel).is_file(), rel)
        self.assertTrue(MANIFEST.is_file())

    def test_manifest_unveraendert_referenziert(self):
        text = _norm()
        for marker in (
            "Nachtrag zum V91 AGATHON SYSTEMMANIFEST",
            "docs/V91-AGATHON-SYSTEMMANIFEST.md",
            "[PR #718/#719]",
            "uebergeordnete Betreiber-Leitlinie",
        ):
            self.assertIn(marker, text, marker)


if __name__ == "__main__":
    unittest.main()
