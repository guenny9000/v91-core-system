"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Tests fuer den Deeskalations-Muster-Detektor (Issue #899,
controller/deeskalation_muster.py). Self-contained: keine Dateien
ausserhalb tempfile/eigener Erzeugung (Dauerregel PR #525), kein
Netz, KEIN_MOCK fuer den Detektor selbst.
"""
from __future__ import annotations

import copy
import importlib
import pathlib
import sys
import unittest

CONTROLLER = pathlib.Path(__file__).resolve().parent.parent / "controller"
if str(CONTROLLER) not in sys.path:
    sys.path.insert(0, str(CONTROLLER))

muster_mod = importlib.import_module("deeskalation_muster")
gate_mod = importlib.import_module("deeskalation_kommunikation")

erkenne_muster = muster_mod.erkenne_muster
antrag_mit_mustern = muster_mod.antrag_mit_mustern
baue_antrag = muster_mod.baue_antrag
MusterFehler = muster_mod.MusterFehler
SCHEMA = muster_mod.SCHEMA
LEXIKON = muster_mod.MUSTER_LEXIKON
GRENZEN = muster_mod._GRENZEN


def _befunde(text):
    return [b["muster"] for b in erkenne_muster(text)]


class TestLexikonKonsistenz(unittest.TestCase):
    def test_schema_pinned(self):
        self.assertEqual(SCHEMA, "v91.deeskalation_muster.v1")

    def test_lexikon_kategorien_gleich_wie_gate(self):
        self.assertEqual(set(LEXIKON), set(gate_mod.ESKALATIONSMUSTER))

    def test_lexikon_eintraege_kleingeschrieben_nicht_leer(self):
        for kategorie, eintraege in LEXIKON.items():
            self.assertTrue(eintraege, kategorie)
            for eintrag in eintraege:
                self.assertIsInstance(eintrag, str)
                self.assertTrue(eintrag.strip())
                self.assertEqual(eintrag, eintrag.lower())

    def test_grenzen_nennen_kernregeln(self):
        joined = " ".join(GRENZEN)
        self.assertIn("UMSCHREIBEN", joined)
        self.assertIn("AUFRUFER-ANGABEN", joined)
        self.assertIn("WIRKUNG UNKNOWN", joined)


class TestErkennung(unittest.TestCase):
    def test_beschimpfung(self):
        befunde = erkenne_muster("Du bist ein Idiot und ein Depp.")
        namen = [b["muster"] for b in befunde]
        self.assertEqual(namen, ["BESCHIMPUNG"])
        self.assertIn("idiot", befunde[0]["belege"])
        self.assertIn("depp", befunde[0]["belege"])

    def test_entmenschlichung(self):
        befunde = erkenne_muster("Diese Leute sind Ungeziefer und Parasiten.")
        # "Parasiten" (Plural) ist nicht im Lexikon -> nur bewusst
        # gepinnte Treffer werden behauptet; "parasit" ohne Wortgrenze
        # in "parasiten" trifft NICHT (Nachbarbuchstabe n).
        self.assertEqual([b["muster"] for b in befunde], [])

    def test_entmenschlichung_singular(self):
        befunde = erkenne_muster("Er ist ein Parasit am System.")
        self.assertEqual([b["muster"] for b in befunde], ["ENTMENSCHLICHUNG"])

    def test_drohung(self):
        befunde = erkenne_muster("Ich bringe dich um, hoerst du.")
        self.assertEqual([b["muster"] for b in befunde], ["DROHUNG"])

    def test_pauschale_zuschreibung(self):
        befunde = erkenne_muster("Die ganzen da oben sind alle korrupt.")
        namen = [b["muster"] for b in befunde]
        self.assertIn("PAUSCHALE_ZUSCHREIBUNG", namen)

    def test_katastrophisierung(self):
        befunde = erkenne_muster("Das ist der totale Untergang, alles bricht zusammen.")
        self.assertEqual(
            [b["muster"] for b in befunde],
            ["KATASTROPHISIERUNG"],
        )

    def test_vergeltungsaufruf(self):
        befunde = erkenne_muster("Wir muessen sie aufrechnen lassen und Rache nehmen.")
        namen = [b["muster"] for b in befunde]
        self.assertEqual(namen, ["VERGELTUNGSAUFRUF"])

    def test_zusspitzung(self):
        befunde = erkenne_muster("Das ist jetzt oder nie, kein Weg zurueck.")
        self.assertEqual([b["muster"] for b in befunde], ["ZUSSPITZUNG"])

    def test_mehrere_muster_gleichzeitig(self):
        text = (
            "Ihr seid alle Unkraut und Gesindel. Wir nehmen Rache, "
            "das ist jetzt oder nie."
        )
        namen = _befunde(text)
        self.assertIn("ENTMENSCHLICHUNG", namen)
        self.assertIn("BESCHIMPUNG", namen)
        self.assertIn("VERGELTUNGSAUFRUF", namen)
        self.assertIn("ZUSSPITZUNG", namen)

    def test_gross_kleinschreibung_egal(self):
        self.assertEqual(_befunde("DU IDIOT!"), ["BESCHIMPUNG"])

    def test_wortgrenze_kein_teilwort_treffer(self):
        # "Brache" enthaelt "rache", darf NICHT als VERGELTUNGSAUFRUF
        # zaehlen (Wortgrenzen-Regel).
        self.assertEqual(_befunde("Auf dem Feld liegt Brache seit Jahren."), [])

    def test_sachliche_kritik_und_warnung_nicht_erkant(self):
        text = (
            "Der Messwert liegt bei 4,7 und ueberschreitet den Grenzwert. "
            "Das ist eine ernste Warnung: Die Anlage muss geprueft werden. "
            "Diese Kritik ist sachlich und bleibt bestehen."
        )
        self.assertEqual(_befunde(text), [])

    def test_belege_stehen_wirklich_im_text(self):
        text = "Du bist ein Vollidiot, jetzt oder nie."
        for befund in erkenne_muster(text):
            for beleg in befund["belege"]:
                self.assertIn(beleg, text.lower())

    def test_determinismus(self):
        text = "Idiot, Rache, Ultimatum: alles im Text."
        self.assertEqual(erkenne_muster(text), erkenne_muster(text))

    def test_originaltext_wird_nicht_veraendert(self):
        text = "Du Idiot."
        kopie = text
        erkenne_muster(text)
        self.assertEqual(text, kopie)


class TestFailClosed(unittest.TestCase):
    def test_leerer_text(self):
        with self.assertRaises(MusterFehler):
            erkenne_muster("   ")

    def test_kein_string(self):
        with self.assertRaises(MusterFehler):
            erkenne_muster(None)

    def test_zahl_als_text(self):
        with self.assertRaises(MusterFehler):
            erkenne_muster(12345)

    def test_id_ungueltig(self):
        with self.assertRaises(MusterFehler):
            baue_antrag(
                id="  ",
                original_text="Sachlicher Text.",
                aussage_status="BELEGT",
                mehrdeutig=False,
                schutzinteressen_betroffen=False,
                akute_gefahr=False,
                legitime_kritik=True,
                externes_system=False,
                autorisierung_extern="NICHT_GEPRUEFT",
            )


class TestAntragMitMustern(unittest.TestCase):
    def test_additive_union_preserves_input_and_optional_fields(self):
        antrag = {
            "id": "existing-1",
            "original_text": "Du Idiot, jetzt oder nie.",
            "eskalationsmuster": ["VERGELTUNGSAUFRUF"],
            "kontext": {"quelle": "synthetisch"},
            "begruendung": "bestehend",
        }
        vorher = copy.deepcopy(antrag)
        ergaenzt = antrag_mit_mustern(antrag)
        self.assertEqual(antrag, vorher)
        self.assertIsNot(ergaenzt, antrag)
        self.assertEqual(
            ergaenzt["eskalationsmuster"],
            ["BESCHIMPUNG", "VERGELTUNGSAUFRUF", "ZUSSPITZUNG"],
        )
        self.assertEqual(ergaenzt["original_text"], antrag["original_text"])
        self.assertEqual(ergaenzt["kontext"], antrag["kontext"])
        self.assertEqual(ergaenzt["begruendung"], "bestehend")

    def test_no_detection_keeps_existing_patterns(self):
        antrag = {
            "original_text": "Ein sachlicher Satz.",
            "eskalationsmuster": ["ZUSSPITZUNG"],
        }
        ergaenzt = antrag_mit_mustern(antrag)
        self.assertEqual(ergaenzt["eskalationsmuster"], ["ZUSSPITZUNG"])
        self.assertEqual(antrag["eskalationsmuster"], ["ZUSSPITZUNG"])

    def test_invalid_inputs_fail_closed(self):
        proben = (
            None,
            [],
            {"original_text": "Text.", "eskalationsmuster": "DROHUNG"},
            {"original_text": " ", "eskalationsmuster": []},
            {"original_text": "Text.", "eskalationsmuster": ["UNBEKANNT"]},
            {"original_text": "Text.", "eskalationsmuster": [None]},
        )
        for antrag in proben:
            with self.subTest(antrag=antrag):
                with self.assertRaises(MusterFehler):
                    antrag_mit_mustern(antrag)


class TestGateIntegration(unittest.TestCase):
    def _antrag(self, text, **kwargs):
        werte = {
            "id": "t-1",
            "original_text": text,
            "aussage_status": "MEINUNG",
            "mehrdeutig": False,
            "schutzinteressen_betroffen": False,
            "akute_gefahr": False,
            "legitime_kritik": False,
            "externes_system": False,
            "autorisierung_extern": "NICHT_GEPRUEFT",
        }
        werte.update(kwargs)
        return baue_antrag(**werte)

    def test_antrag_durchlaeuft_gate_ohne_fehler(self):
        antrag = self._antrag("Ein voellig sachlicher Satz.")
        # baue_antrag setzt nur erlaubte Gate-Felder.
        ergebnis = gate_mod.pruefe_antrag(antrag)
        self.assertEqual(ergebnis["entscheidung"], "KEIN_BEDARF")

    def test_erkannte_muster_im_gate_ohne_vorschlag(self):
        antrag = self._antrag("Du Idiot, das war falsch.")
        ergebnis = gate_mod.pruefe_antrag(antrag)
        self.assertEqual(ergebnis["entscheidung"], "DEESKALATIONS_BEDARF")
        self.assertEqual(ergebnis["eskalationsmuster"], ["BESCHIMPUNG"])

    def test_drohung_erkannt_gate_leitet_weiter(self):
        antrag = self._antrag("Ich bringe dich um.")
        ergebnis = gate_mod.pruefe_antrag(antrag)
        self.assertEqual(ergebnis["entscheidung"], "WEITERLEITEN_AN_MENSCH")

    def test_detektor_setzt_akute_gefahr_niemals_selbst(self):
        # DROHUNG im Text, Aufrufer sagt akute_gefahr=False -> der
        # Detektor darf das Feld NICHT umsetzen (DETEKTION !=
        # BEWERTUNG); das Gate entscheidet allein aus der Drohung.
        antrag = self._antrag("Ich bringe dich um.", akute_gefahr=False)
        self.assertFalse(antrag["akute_gefahr"])
        ergebnis = gate_mod.pruefe_antrag(antrag)
        self.assertEqual(ergebnis["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("DROHUNG_BETREIBER_PRUEFEN", antrag["begruendung"])

    def test_begruendung_traegt_belege(self):
        antrag = self._antrag("Du Idiot.")
        self.assertIn("idiot", antrag["begruendung"])
        self.assertIn("MUSTER_PER_LEXIKON_ERKANNT", antrag["begruendung"])

    def test_originaltext_bleibt_byte_identisch(self):
        text = "Du Idiot, Rueckgabe unveraendert."
        antrag = self._antrag(text)
        self.assertEqual(antrag["original_text"], text)


class TestSelfCheckCLI(unittest.TestCase):
    def test_self_check_liefert_unknown_ehrlich(self):
        bericht = muster_mod._self_check()
        self.assertEqual(bericht["mechanismus"], "getestet")
        self.assertEqual(bericht["reale_messungen"], "NICHT_GEPRUEFT")
        self.assertEqual(bericht["fehler"], [])

    def test_cli_self_check_exit_0(self):
        self.assertEqual(muster_mod.main(["--self-check"]), 0)

    def test_cli_text_erkannt_exit_1(self):
        self.assertEqual(muster_mod.main(["--text", "Du Idiot."]), 1)

    def test_cli_text_ohnen_muster_exit_0(self):
        self.assertEqual(muster_mod.main(["--text", "Alles sachlich."]), 0)

    def test_cli_leerer_text_fail_closed_exit_2(self):
        self.assertEqual(muster_mod.main(["--text", "  "]), 2)


if __name__ == "__main__":
    unittest.main()
