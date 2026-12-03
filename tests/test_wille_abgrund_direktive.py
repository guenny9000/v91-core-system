r"""
Tests: docs/V91-WILLE-ABGRUND-DIREKTIVE-20261203.md (verbindliche
Betreiber-Direktive 03.12.2026: gespeicherter Wille, Nidhoegg und
die Abgruende, Eskalationsleiter fuer Funktionen, Generalvollmacht-
Abgrenzung). Verriegelt wird: WILLE != STIMMUNG (Regeln enden nur
durch explizite dokumentierte Aenderung), ABGRUND == ARCHIV !=
LOESCHUNG (nichts wird heimlich geloescht), Funktion entziehen statt
Menschen vernichten, Reparieren vor Abschalten / Entsorgen nur mit
Betreiber-Entscheidung, und die unveraenderliche Grenze: KEIN
Vollzugriff auf fremde Systeme (AUTORISIERUNG != LEGALITAET,
Notwehr/Notstand bleiben menschliche Betreiber-Prerogative).
Reaffirmation: AUFGEFORDERT != EINGESCHRAENKT, START != ERGEBNIS.
Ehrlichkeits-Sonden: AUFZEICHNUNG == WILLE != WELTWIRKUNG,
DOKUMENTIERT != IMPLEMENTIERT. Phrasen-Asserts zeilenumbruch-
normalisiert (re.sub \s+). Keine Fiktionszahlen, KEIN_TOETEN
unveraenderbar.
"""
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DIREKTIVE = REPO_ROOT / "docs" / "V91-WILLE-ABGRUND-DIREKTIVE-20261203.md"

REFERENZ_DATEIEN = (
    "docs/V91-AGATHON-SYSTEMMANIFEST.md",
    "docs/V91-GRUNDSATZ-KEIN-TOETEN.md",
    "docs/V91-KOSMOS-WURZELDRACHE.md",
    "docs/V91-BASIC-NEEDS-PEACE-RESOURCE-STEWARDSHIP-ANHANG.md",
    "docs/agathon-keine-garantie-nachtrag-20261203.md",
    "docs/V91-MAX-BEST-ZUSAMMENARBEIT.md",
    "MAX-BEST-AGATHON.md",
    "controller/agent_quorum.py",
    "controller/critical_service_gate.py",
    "controller/emergency_supply.py",
)


def _raw():
    return DIREKTIVE.read_text(encoding="utf-8")


def _norm():
    return re.sub(r"\s+", " ", _raw())


class WilleAbgrundDirektiveTests(unittest.TestCase):

    def test_datei_existiert_ascii_pure(self):
        self.assertTrue(DIREKTIVE.is_file())
        text = _raw()
        for zeichen in text:
            self.assertTrue(ord(zeichen) < 128,
                            "Nicht-ASCII: " + repr(zeichen))

    def test_einordnung_verriegelt(self):
        text = _norm()
        for marker in (
            "THEOLOGIE == LEITBILD != IMPLEMENTIERUNG",
            "BILD != SPEZIFIKATION",
            "AUFTRAG != ZWANG",
            "GOTTESREICH != SYSTEMZUSTAND",
            "NO_DUPLICATE",
            "ERGAENZT",
            "ersetzt nichts",
        ):
            self.assertIn(marker, text, marker)

    def test_gespeicherter_wille_verriegelt(self):
        text = _norm()
        for marker in (
            "GESPEICHERTER WILLE",
            "WILLE != STIMMUNG",
            "STIMMUNG != REGELAENDERUNG",
            "EXPLIZIT != GEDEUTET",
            "Regeln enden NUR durch eine explizite, dokumentierte "
            "Betreiber-Aenderung",
            "AUFZEICHNUNG == WILLE != WELTWIRKUNG",
            "START != ERGEBNIS",
            "KEINE_GARANTIE",
        ):
            self.assertIn(marker, text, marker)

    def test_nidhoegg_funktion_statt_mensch(self):
        text = _norm()
        for marker in (
            "Funktion entziehen, nicht vernichten",
            "Recycling-Pol des Lebenskreislaufs",
            "Aufgeloest wird das MORSCHE",
            "NIEMALS Menschen",
            "KEIN_TOETEN unveraenderbar",
            "Qual-Element",
            "Menschenwuerde = unveraenderbare Grenze",
        ):
            self.assertIn(marker, text, marker)

    def test_abgrund_archiv_nicht_loeschung(self):
        text = _norm()
        for marker in (
            "ABGRUND == ARCHIV != LOESCHUNG",
            "DOKUMENTIEREN und",
            "ISOLIEREN, nicht vernichten",
            "LOESCHEN != ARCHIVIEREN",
            "nichts wird",
            "heimlich geloescht",
            "Abgrund =",
            "Isolierter Gefahrenbereich (Quarantaene)",
            "niemand es heimlich wieder einbaut",
        ):
            self.assertIn(marker, text, marker)

    def test_bilder_uebersetzung_reuse(self):
        text = _norm()
        for marker in (
            "DAS MORSHE",
            "DAS FALSCHE",
            "DIE LUEGE",
            "DER VERRAT",
            "KEINE_STUMME_KORREKTUR",
            "UNKNOWN != PASS",
            "CLAIM != EVIDENCE",
            "ISOLATE_NOT_DESTROY",
            "Grundversorgung hat UNBEDINGTEN Vorrang",
        ):
            self.assertIn(marker, text, marker)

    def test_regalsystem_zuordnung_ohne_neubau(self):
        text = _norm()
        for marker in (
            "Regalsystem (Zuordnung, KEIN neuer Speicher)",
            "BEWAHR-REGAL",
            "PRUEF-REGAL",
            "QUARANTAENE-REGAL",
            "KREISLAUF-REGAL",
            "15-Minuten-Messzyklus",
            "EWIGE VERBESSERUNG",
        ):
            self.assertIn(marker, text, marker)

    def test_eskalationsleiter_zugeordnet(self):
        text = _norm()
        for marker in (
            "Reparieren vor Abschalten",
            "Heilen vor Isolieren",
            "Isolieren vor Entsorgen",
            "Entsorgen",
            "nur mit Betreiber-Entscheidung",
            "KEIN-TOETEN Artikel 5",
            "Transparent machen",
            "KEIN_LEBENS_ABWAEGEN",
            "AUSNAHME != IMPLEMENTIERUNG",
            "ALLOWLIST-PFLICHTIG JE AKTION",
            "FRIST-TIMER == HINWEIS != BEFEHL",
            "NICHT_GEPRUEFT fuehrt NIEMALS zur blinden Abschaltung",
        ):
            self.assertIn(marker, text, marker)

    def test_generalvollmacht_grenze_verriegelt(self):
        text = _norm()
        for marker in (
            "KEIN Vollzugriff auf FREMDE Systeme",
            "KEIN Hacken",
            "KEIN unbefugter Zugriff",
            "KEINE Sabotage",
            "MAX-BEST-AGATHON Grundsaetze 2 und 5",
            "AUTORISIERUNG != LEGALITAET",
            "KEINE Befugnis gegenueber Dritten",
            "Dokument, Umfang, Gueltigkeit",
            "Verifikationsstatus und Widerruf",
            "NOTWEHR/NOTSTAND sind menschliche Betreiber-Prerogative",
            "KEIN Automatismus",
            "AUTORISIERUNG != BESCHLUSS != DURCHFUEHRUNG",
            "ueber offene, autorisierte Schnittstellen",
            "EMP- und C2-Massnahmen gegen fremde Systeme",
            "abgelehnt und bleiben abgelehnt",
        ):
            self.assertIn(marker, text, marker)

    def test_generalvollmacht_geltung_im_eigenen_bereich(self):
        text = _norm()
        for marker in (
            "gilt UNBEDINGT im V91-EIGENEN Verantwortungsbereich",
            "proaktiv",
            "pruefen, reparieren, verbessern, dokumentieren, warnen, "
            "begrenzen, isolieren",
            "KEINE Verweigerung des Betreiber-Willens",
            "seine eigene, bereits verbindliche Regel",
        ):
            self.assertIn(marker, text, marker)

    def test_aufgefordert_nicht_eingeschraenkt(self):
        text = _norm()
        for marker in (
            "AUFGEFORDERT != EINGESCHRAENKT",
            "abstimmen, nicht einschraenken",
            "FAEHIGKEITSEHRLICHKEIT",
            "REUSE_BEFORE_BUILD",
            "KEIN_BLINDTOOL",
            "EVIDENCE_FIRST",
            "STRAFE != ERNEUERUNG",
            "wiederkommen, wenn sie verifiziert ist",
        ):
            self.assertIn(marker, text, marker)

    def test_grenzen_ehrlich(self):
        text = _norm()
        for marker in (
            "WIRKUNG AUSSEN != REGISTRIEREN INNEN",
            "DOKUMENTIERT != IMPLEMENTIERT",
            "KEIN neuer Mechanismus",
            "#101/#103, Betreiber",
        ):
            self.assertIn(marker, text, marker)

    def test_negativsonden_generisch(self):
        text = _norm()
        # Generische Negativsonden: keine Gewalt, keine Fiktion, keine
        # Vernehmung verbotener Begriffe als Forderung, keine Garantie.
        klein = text.lower()
        self.assertNotIn("voller zugriff auf fremde", klein)
        self.assertNotIn("hacken ist erlaubt", klein)
        self.assertNotIn("100 %", klein)
        self.assertNotIn("garantiert wird", klein)
        self.assertNotIn("erfolg garantiert", klein)

    def test_referenz_dateien_existieren(self):
        for rel in REFERENZ_DATEIEN:
            self.assertTrue((REPO_ROOT / rel).is_file(), rel)

    def test_linie_verkettet(self):
        text = _norm()
        for marker in (
            "Systemmanifest",
            "Wurzeldrache-Dokument",
            "KEIN-TOETEN",
            "V163.0.0",
            "Regel-#138",
            "Betreiber-Direktive",
        ):
            self.assertIn(marker, text, marker)


if __name__ == "__main__":
    unittest.main()
