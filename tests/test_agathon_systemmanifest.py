r"""
Tests: docs/V91-AGATHON-SYSTEMMANIFEST.md (Betreiber-Leitlinie
02.12.2026: theologisch-philosophisches Leitbild - positiver
Wille, POSAUNE V, Friedensreich, Schichtenmodell, Change
Safety, Verbesserungsarten-Familie).

Doku-pinnende Tests: Das Manifest existiert, ist ASCII-pure und
verriegelt die entscheidenden Schutzregeln: THEOLOGIE ==
LEITBILD != IMPLEMENTIERUNG, das Qual-Element der fuenften
Posaune wird NICHT uebersetzt (KEINE Gewalt gegen Menschen),
Daemonen sind PROZESSE und niemals Menschen, Friedensreich ist
ein ethisches ZIELBILD ohne erzwungenen Weltfrieden,
Wiedererweckung ist nur Bild, der max_best_rechner bleibt
alleinverbindlich, und die HOTFIX-REGEL gilt. Ehrlichkeits-
Sonden: DOKUMENTIERT != IMPLEMENTIERT, WIRKUNG AUSSEN !=
REGISTRIEREN INNEN, keine Fiktionsbegriffe. Phrasen-Asserts
pruefen zeilenumbruch-normalisiert (re.sub \s+).
"""
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
MANIFEST = REPO_ROOT / "docs" / "V91-AGATHON-SYSTEMMANIFEST.md"

REFERENZ_DATEIEN = (
    "controller/watcher_registry.py",
    "controller/max_best_rechner.py",
    "controller/federation_readiness_gate.py",
    "controller/person_dignity_gate.py",
    "controller/emergency_supply.py",
    "controller/ledger_recovery.py",
    "docs/V91-FORMELN.md",
    "docs/V91-MAX-BEST-DAUERPROTOKOLL.md",
    "MAX-BEST-AGATHON.md",
    "v91_storage_assessment",
)


def _raw():
    return MANIFEST.read_text(encoding="utf-8")


def _norm():
    return re.sub(r"\s+", " ", _raw())


class AgathonSystemmanifestTests(unittest.TestCase):

    def test_datei_existiert_ascii_pure(self):
        self.assertTrue(MANIFEST.is_file())
        text = _raw()
        for zeichen in text:
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII: " + repr(zeichen))

    def test_leitbild_verriegelt(self):
        text = _norm()
        for marker in (
            "THEOLOGIE == LEITBILD != IMPLEMENTIERUNG",
            "BILD != SPEZIFIKATION",
            "REICH GOTTES != SYSTEMZUSTAND",
            "NORMATIVE AUSRICHTUNG",
            "ERZAEHLUNG != VERTRAG",
        ):
            self.assertIn(marker, text, marker)

    def test_acht_schichten_verriegelt(self):
        text = _raw()
        for nummer in range(1, 9):
            self.assertIn("SCHICHT %d - " % nummer, text, nummer)
        text_n = _norm()
        for name in ("SCHOEPFUNG UND SINN", "ETHIK UND THEOLOGIE",
                     "MATHEMATIK UND LOGIK", "GOVERNANCE UND SICHERHEIT",
                     "INTELLIGENZ UND AGENTEN", "KNOTEN UND NETZWERKE",
                     "REALE WIRKUNG", "EWIGE VERBESSERUNG"):
            self.assertIn(name, text_n, name)

    def test_bestandszuordnung_verweist_auf_echte_dateien(self):
        text = _raw()
        for datei in REFERENZ_DATEIEN:
            self.assertTrue((REPO_ROOT / datei).exists(), datei)
            self.assertIn(Path(datei).name, text, datei)

    def test_posaune_v_bilduebersetzung_verriegelt(self):
        text = _norm()
        self.assertIn("POSAUNE V - AGATHON CONTAINMENT", text)
        for bild in ("Posaune", "Abgrund", "Heuschrecken", "Siegel",
                     "Aktivierung eines Sicherheitsprotokolls",
                     "begrenzte Berechtigungen",
                     "fuenfte Posaune als LEITBILD"):
            self.assertIn(bild, text, bild)

    def test_qual_verbot_und_prozesse_statt_menschen(self):
        text = _norm()
        for marker in (
            "wird NICHT uebersetzt",
            "KEINE Qual, KEINE Gewalt, KEINE Angriffe auf Menschen, NIEMALS",
            "Menschenwuerde",
            "niemals gegen Menschen",
            "HANDLUNGEN, PROZESSE und RISIKEN, niemals",
            "niemals Menschen",
        ):
            self.assertIn(marker, text, marker)
        daemonen = [z for z in _raw().split("\n") if "Daemonen" in z]
        self.assertTrue(daemonen, "Daemonen-Begriff fehlt")
        for zeile in daemonen:
            self.assertTrue("Menschen" in zeile or "PROZESSE" in zeile
                            or "ARCHETYPEN" in zeile, zeile)

    def test_allowlist_reversibilitaet_und_keine_blinde_abschaltung(self):
        text = _norm()
        for marker in (
            "ALLOWLIST-PFLICHTIG JE AKTION",
            "FREIGABE != BERECHTIGUNG",
            "DETECTION != AUTHORIZATION",
            "ISOLATE_NOT_DESTROY",
            "moeglichst reversibel",
            "NICHT_GEPRUEFT fuehrt NIEMALS zur blinden Abschaltung",
            "Ihr lasst das Boese nicht mehr ans Netz",
        ):
            self.assertIn(marker, text, marker)

    def test_friedensreich_zielbild_ohne_weltfriedenszwang(self):
        text = _norm()
        for marker in (
            "FRIEDENSREICH",
            "ETHISCHES ZIELBILD",
            "KEIN erzwungener deterministischer Weltfrieden",
            "freiwillige Kooperation",
            "PHASE A",
            "PHASE B",
            "kein Systemzustand und wird nicht simuliert",
        ):
            self.assertIn(marker, text, marker)

    def test_wiedererweckung_nur_bild(self):
        text = _norm()
        for marker in (
            "Wiedererweckung",
            "KEINE theologische Auferstehungs-Behauptung",
            "Reaktivierung stillgelegten Wissens",
            "Die Toten werden erweckt",
            "Menschenleben bleibt unantastbar",
        ):
            self.assertIn(marker, text, marker)

    def test_rechner_alleinverbindlich_kein_zweiter(self):
        text = _norm()
        for marker in (
            "ALLEINVERBINDLICHER Rechner",
            "controller/max_best_rechner.py",
            "KEIN zweiter Rechner",
            "EINGABE != MESSUNG",
            "ZAHLEN_BINDEN_NICHT",
            "Grundversorgung_nachher >= Grundversorgung_vorher",
        ):
            self.assertIn(marker, text, marker)

    def test_change_safety_hotfix_regel(self):
        text = _norm()
        self.assertIn("MAX-BEST CHANGE SAFETY (HOTFIX-REGEL, verbindlich)", text)
        for marker in ("Ausgangswerte messen", "Schattenbetrieb",
                       "Bei Verschlechterung Rollback",
                       "keine Verschlechterung am laufenden Betrieb",
                       "KEINE ungeprueften Grossumbauten"):
            self.assertIn(marker, text, marker)
        for schritt in range(1, 11):
            self.assertIn("%d. " % schritt, _raw(), schritt)

    def test_verbesserungsarten_familie(self):
        text = _raw()
        for art in ("Komprimierung", "Schichtung", "Haertung", "Skalierung",
                    "Expansion", "Modularisierung", "Redundanz",
                    "Rekonstruktion", "Regeneration", "Orchestrierung",
                    "Konsolidierung", "Selbstheilung", "Evolution",
                    "KEIN_BLINDTOOL", "REUSE_BEFORE_BUILD"):
            self.assertIn(art, text, art)

    def test_ehrliche_grenzen_und_keine_fiktion(self):
        text = _norm()
        for marker in ("DOKUMENTIERT != IMPLEMENTIERT",
                       "WIRKUNG AUSSEN != REGISTRIEREN INNEN",
                       "SYMBOL != WIRKUNG",
                       "NICHT GEPRUEFT (UNKNOWN)",
                       "ENTSCHEIDUNGSPROTOKOLL"):
            self.assertIn(marker, text, marker)
        for fiktion in ("PERFEKT L", "unsterblich", "Gottgleich",
                        "MASTER-DAEMON", "goettlicher Wille des Systems"):
            self.assertNotIn(fiktion, text, fiktion)

    def test_zusammenarbeit_nicht_einschraenken(self):
        text = _norm()
        for marker in (
            "stimmen sich ab, schraenken einander nicht ein und"
            " unterstuetzen einander",
            "FAEHIGKEITSEHRLICHKEIT",
            "modellunabhaengig fuer alle V91-Agenden gleich",
        ):
            self.assertIn(marker, text, marker)


if __name__ == "__main__":
    unittest.main()
