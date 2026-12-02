"""
Tests: docs/structure-reviews/ EU-Batterieverordnung-Recycling-
Kreislauf-Lagebild 02.12.2026 (Betreiber-Auftrag 'proaktive
Weltverbesserung, Schutz von Planet, Ressourcen und Schoepfung,
keine Toetung'; offenes Restfeld #454).

Doku-pinnende Tests: Der Datensatz existiert, besteht den echten
Validator (controller.structure_review.evaluate_structure) und
traegt die erwarteten EUR-Lex-Quellen sowie BELEGT/PROBLEM_BELEGT/
NICHT_GEPRUEFT-Zaehlungen. Verriegelt werden die REALen Quoten
der VO (EU) 2023/1542 (Materialrueckgewinnung, Recyclinginhalt,
Sammelziele, Batteriepass) und der dokumentierte Sorgfaltspflicht-
Aufschub durch VO (EU) 2025/1561. Ehrlichkeits-Sonden: NICHT_GEPRUEFT
bleibt ohne Evidenz (KEIN 0-Ersatz), die ungemessenen
Masterplan-Behauptungen (0 % CO2, 0 % Artensterben) und die
regelwidrigen EMP/C2-Server-Vorsaetze kommen NICHT vor.
BELEGT ist eine belegte Einschaetzung, keine unabhaengige
Bestaetigung; REGEL != ERFUELLUNG.
"""
import json
import unittest
from pathlib import Path

from controller.structure_review import (
    STATUS_BELEGT,
    STATUS_PROBLEM,
    STATUS_UNGEPRUEFT,
    evaluate_structure,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = REPO_ROOT / "docs" / "structure-reviews" / (
    "eu-batterieverordnung-recycling-kreislauf-2026.json"
)


def _load():
    with DATASET_PATH.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    return data, DATASET_PATH.read_text(encoding="utf-8")


class BatterieverordnungLagebildTests(unittest.TestCase):

    def test_datei_existiert_und_validator_passiert(self):
        self.assertTrue(DATASET_PATH.is_file())
        data, _ = _load()
        result = evaluate_structure(data)
        self.assertEqual("NEGATIVE_FINDING_PROBLEMS_BELEGT", result["verdict"])
        self.assertEqual(5, result["criteria_belegt"])
        self.assertEqual(1, result["criteria_problem_belegt"])
        self.assertEqual(1, result["criteria_ungeprueft"])
        self.assertEqual(["menschenrechtsvertraeglichkeit"], result["problems"])
        self.assertEqual(["missbrauchsrisiken"], result["ungeprueft"])

    def test_quellen_eurlex_offiziell(self):
        data, _ = _load()
        for kriterium in ("gesellschaftlicher_nutzen", "kosten_und_ressourcenverbrauch",
                          "transparenz", "nachhaltigkeit"):
            self.assertIn("https://eur-lex.europa.eu/",
                          data["criteria"][kriterium]["source"], kriterium)
        self.assertIn("CELEX:32023R1542", data["criteria"]
                      ["gesellschaftlicher_nutzen"]["source"])

    def test_materialrueckgewinnung_2027_2031_verriegelt(self):
        data, _ = _load()
        evidence = data["criteria"]["gesellschaftlicher_nutzen"]["evidence"]
        self.assertEqual(STATUS_BELEGT,
                          data["criteria"]["gesellschaftlicher_nutzen"]["status"])
        for erwartet in ("50 % Ende 2027", "80 % Ende 2031",
                         "90 % Ende 2027", "95 % Ende 2031"):
            self.assertIn(erwartet, evidence, erwartet)

    def test_recyclinginhalt_2031_2036_verriegelt(self):
        data, _ = _load()
        evidence = data["criteria"]["kosten_und_ressourcenverbrauch"]["evidence"]
        self.assertEqual(STATUS_BELEGT,
                          data["criteria"]["kosten_und_ressourcenverbrauch"]["status"])
        for erwartet in ("18.08.2031", "Kobalt 16 %", "Blei 85 %", "Lithium 6 %",
                         "Nickel 6 %", "18.08.2036", "Kobalt 26 %", "Lithium 12 %",
                         "Nickel 15 %", "65 %", "70 %"):
            self.assertIn(erwartet, evidence, erwartet)

    def test_sammelziele_und_batteriepass_verriegelt(self):
        data, _ = _load()
        evidence = data["criteria"]["gesellschaftlicher_nutzen"]["evidence"]
        for erwartet in ("63 % Ende 2027", "73 % Ende 2030",
                         "51 % Ende 2028", "61 % Ende 2031", "18.02.2027"):
            self.assertIn(erwartet, evidence, erwartet)

    def test_due_diligence_aufschub_problem_belegt(self):
        data, _ = _load()
        menschenrechte = data["criteria"]["menschenrechtsvertraeglichkeit"]
        self.assertEqual(STATUS_PROBLEM, menschenrechte["status"])
        for erwartet in ("2025/1561", "18.08.2027", "18.08.2025", "Omnibus-IV"):
            self.assertIn(erwartet, menschenrechte["evidence"], erwartet)
        self.assertIn("CELEX:32025R1561", menschenrechte["source"])

    def test_nicht_geprueft_bleibt_ehrlich(self):
        data, _ = _load()
        for name, entry in data["criteria"].items():
            if entry["status"] == STATUS_UNGEPRUEFT:
                self.assertEqual("", entry["evidence"], name)
                self.assertEqual("", entry["source"], name)
                self.assertEqual("", entry["assessed_at"], name)

    def test_keine_fiktiven_masterplan_behauptungen(self):
        _, text = _load()
        self.assertIn("NICHT_GEPRUEFT", text)
        self.assertIn("REGEL != ERFUELLUNG", text)
        for verbot in ("0 % CO2", "0 % Artensterben", "Artensterben: 0 %",
                       "EMP", "C2-Server", "PERFEKT L", "MASTER-DAEMON"):
            self.assertNotIn(verbot, text, verbot)

    def test_speicher_assessment_rueckbezug_verriegelt(self):
        data, _ = _load()
        note = data["note"]
        for erwartet in ("v91_storage_assessment", "Recyclinggutschrift",
                         "SEPARAT BELEGTE", "KEIN Zweitbewertungssystem",
                         "DATENBASIS != MESSUNG"):
            self.assertIn(erwartet, note, erwartet)


if __name__ == "__main__":
    unittest.main()
