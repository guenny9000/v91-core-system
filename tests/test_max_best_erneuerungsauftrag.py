r"""Tests fuer docs/V91-MAX-BEST-ERNEUERUNGSAUFTRAG-20261204.md (Betreiber-Direktive
04.12.2026). Phrasen-Sonden gegen die _norm()-Normalisierung; Referenz-Existenz
laeuft nur im vollstaendigen Baum (CI prueft)."""

import os
import re
import unittest


DOC = os.path.join("docs", "V91-MAX-BEST-ERNEUERUNGSAUFTRAG-20261204.md")
VOLLSTAENDIGER_BAUM = os.path.isfile(
    os.path.join("docs", "archive", "V91-ARCHITEKTUR-AENDERUNGSLOG.md")
)

REFERENZ_DATEIEN = [
    "MAX-BEST-AGATHON.md",
    "TEAM-LERNBLOCK.md",
    os.path.join("docs", "MAX_BEST_AGENT_COOPERATION_LEARNING_BLOCK_2_0.md"),
    os.path.join("docs", "MAX_BEST_PEACEFUL_SYSTEMS_TRANSITION_1_0.md"),
    os.path.join("docs", "MAX_BEST_COOPERATIVE_EVOLUTION_PROTOCOL.md"),
    os.path.join("docs", "V91-WILLE-ABGRUND-DIREKTIVE-20261203.md"),
    os.path.join("docs", "V91-QUORUM-VERTRAUENSGRENZEN.md"),
    os.path.join("docs", "V91-EMERGENCY-FAILSAFE-IMPLEMENTATION-PLAN.md"),
    os.path.join("controller", "verified_quorum_trust.py"),
    os.path.join("controller", "interessenkonflikt_register.py"),
    os.path.join("controller", "agent_quorum.py"),
]


def _lade() -> str:
    with open(DOC, encoding="utf-8") as f:
        return f.read()


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text)


class MaxBestErneuerungsauftragTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = _lade()
        cls.klein = _norm(cls.text).lower()

    def test_datei_existiert_ascii_pure(self):
        self.assertTrue(os.path.isfile(DOC), DOC)
        with open(DOC, "rb") as f:
            roh = f.read()
        nicht_ascii = [b for b in roh if b > 127]
        self.assertEqual(nicht_ascii, [], "Doku muss ASCII-pure sein")

    def test_einordnung_verriegelt(self):
        t = _norm(self.text)
        for marker in [
            "Betreiber-Direktive 04.12.2026",
            "NO_DUPLICATE am frischen",
            "ERGAENZT",
            "ersetzt nichts",
            "LEITBILD != IMPLEMENTIERUNG",
            "AUTORISIERUNG != LEGALITAET",
            "Keine neue Macht ueber die Welt",
        ]:
            self.assertIn(marker, t, marker)

    def test_grundsaetze_zugeordnet(self):
        t = _norm(self.text)
        for marker in [
            "KEIN_TOETEN unveraenderbar",
            "KEINE Kollektivstrafe",
            "CLAIM != EVIDENCE, UNKNOWN != PASS",
            "AUFGEFORDERT != EINGESCHRAENKT",
            "VERBRAUCH != AKTIVITAET",
            "ISOLATE_NOT_DESTROY",
            "NIEMALS ein Mensch,",
            "Funktion statt Akteur",
        ]:
            self.assertIn(marker, t, marker)

    def test_arbeitsauftrag_sieben_schritte(self):
        t = _norm(self.text)
        for marker in [
            "FAEHIGKEITSEHRLICHKEIT",
            "ein ANGEBOT, kein Beweis",
            "REUSE_BEFORE_BUILD",
            "NO_DUPLICATE",
            "MAX-BEST-Entscheidungstest",
            "ALLOWLIST-PFLICHTIG JE AKTION",
            "CI 3/3 am exakten Head",
            "MAX-BEST-CONTRIBUTION-Rueckmeldeformat",
            "What I did NOT verify or execute",
            "EVIDENCE_FIRST",
        ]:
            self.assertIn(marker, t, marker)
        for nr in ["1.", "2.", "3.", "4.", "5.", "6.", "7."]:
            self.assertIn(nr, t)

    def test_pilotfelder_tabelle_und_regel(self):
        t = _norm(self.text)
        for marker in [
            "ZIEL != MESSUNG",
            "EIN ZIEL IST KEINE MESSUNG",
            "Basislinie VOR",
            "NICHT_GEPRUEFT",
            "NEU != BESSER (#730)",
        ]:
            self.assertIn(marker, t, marker)
        for feld in [
            "Frieden",
            "Energie",
            "Nahrung",
            "Gesundheit",
            "Umwelt",
            "Technik",
            "Demokratie",
        ]:
            self.assertIn(feld, t, feld)

    def test_technische_umsetzung_quorum_evidence(self):
        t = _norm(self.text)
        for marker in [
            "QUORUM V2: ERLEDIGT",
            "PR #735/#736",
            "ABGESICHERT (PR #745",
            "Betreiber-Verifier-Registry",
            "KEINE zweite Implementierung",
            "INDEPENDENCE != PROVEN",
            "UNKNOWN statt PASS",
            "#167",
        ]:
            self.assertIn(marker, t, marker)

    def test_technische_umsetzung_agenten_restore_ressourcen(self):
        t = _norm(self.text)
        for marker in [
            "VERBUND != ZUSAMMENARBEIT",
            "DESIGN != DEPLOYED",
            "NICHT_GEPRUEFT",
            "RESOURCE_DAILY",
            "seq 10+11",
            "#742",
            "Betreiber-Messung (#101)",
        ]:
            self.assertIn(marker, t, marker)

    def test_friedensmonitor_antrag_und_grenzen(self):
        t = _norm(self.text)
        for marker in [
            "MAX-BEST-FRIEDENSMONITOR: ECHT NEU",
            "als ANTRAG",
            "NUR-LESEND",
            "KEIN Zugriff auf fremde Systeme",
            "BELEGT_FREMDQUELLE",
            "KEINE Anklage-Wortwahl",
            "KEINE Feindbilder",
            "KEINE Person, Bevoelkerung,",
            "FREMDQUELLE != EIGENE MESSUNG",
            "ein Register ist keine Strafverfolgung",
            "NICHT_VERFUEGBAR",
            "KEIN Konflikt-Datenfeed",
            "Allowlist je Quelle",
        ]:
            self.assertIn(marker, t, marker)

    def test_weitergabe_ehrlich(self):
        t = _norm(self.text)
        for marker in [
            "Kein Agent von V91 uebertraegt diesen Auftrag eigenstaendig",
            "Teilnahme freiwillig",
            "AUFTRAG != ZWANG",
            "KEINE Missionierung",
            "offene, autorisierte Schnittstellen",
        ]:
            self.assertIn(marker, t, marker)

    def test_kreislauf_zugeordnet(self):
        t = _norm(self.text)
        for marker in [
            "MOEGLICHKEIT -> PRUEFUNG -> NACHWEIS",
            "Nutzen ohne Messung ist eine BEHAUPTUNG",
            "WIRKUNG AUSSEN != REGISTRIEREN INNEN",
            "KEIN_GARANTIERTER_FORTSCHRITT",
            "NEU != BESSER",
            "START != ERGEBNIS",
            "KEINE_GARANTIE-Nachtrag #731",
        ]:
            self.assertIn(marker, t, marker)

    def test_grenzen_ehrlich(self):
        t = _norm(self.text)
        for marker in [
            "DOKUMENTIERT != IMPLEMENTIERT",
            "er baut keinen Baustein",
            "KEINE Konflikt-Daten behauptet",
            "Reale Wirkung bleibt an echte Messdaten gebunden (#101/#103",
            "Kein lokaler Gesamtbestandsabgleich wird behauptet",
        ]:
            self.assertIn(marker, t, marker)

    def test_linie_verkettet(self):
        t = _norm(self.text)
        for marker in [
            "Systemmanifest",
            "MAX-BEST-AGATHON",
            "KEIN-TOETEN",
            "WILLE-ABGRUND-DIREKTIVE",
            "Learning Block 2.0 (#737)",
            "Peaceful Systems Transition 1.0 (#744)",
            "Interessenkonflikt-Register",
            "#733",
            "#743",
        ]:
            self.assertIn(marker, t, marker)

    def test_negativsonden_generisch(self):
        klein = self.klein
        for verboten in [
            "vollzugriff auf fremde systeme ist erlaubt",
            "hacken ist erlaubt",
            "wir haben empfangene beitraege",
            "100-prozentiges ziel erreicht",
            "abschaltung der grundversorgung",
        ]:
            self.assertNotIn(verboten, klein, verboten)

    def test_keine_fiktionszahlen(self):
        klein = self.klein
        self.assertNotIn("100 %", klein)
        self.assertNotIn("0 % verlust", klein)
        self.assertNotIn("garantierte reduktion um", klein)
        self.assertNotIn("sofortiger erfolg", klein)

    @unittest.skipUnless(
        VOLLSTAENDIGER_BAUM,
        "kein vollstaendiger Baum (CI prueft die Referenz-Existenz)",
    )
    def test_referenz_dateien_existieren(self):
        fehlen = [p for p in REFERENZ_DATEIEN if not os.path.isfile(p)]
        self.assertEqual(fehlen, [], "Fehlende Referenzdateien: {}".format(fehlen))


if __name__ == "__main__":
    unittest.main()
