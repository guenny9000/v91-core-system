"""
Tests: docs/structure-reviews/ Weltlage-Lagebilder 02.12.2026
(zwei Datensaetze zu den Betreiber-Prioritaeten Menschenrechte Iran
und Ukraine-Krieg/UN-Charta, beidseitig nach UN-Quellen).

Doku-pinnende Tests: Jeder Datensatz existiert, besteht den echten
Validator (controller.structure_review.evaluate_structure) und
traegt die erwarteten Quellen-URLs sowie BELEGT/PROBLEM_BELEGT/
NICHT_GEPRUEFT-Zaehlungen. Ehrlichkeits-Sonden: NICHT_GEPRUEFT
bleibt ohne Evidenz (KEIN 0-Ersatz), eigene Opferzahlen werden
NICHT erfunden, und der Ukraine-Datensatz ist BEIDSEITIG
(dokumentierte COI-Befunde zu russischen UND ukrainischen
Verstossen - keine Anklage auf Zuruf in keine Richtung).
BELEGT ist eine belegte Einschaetzung, keine unabhaengige
Bestaetigung.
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
DATASET_DIR = REPO_ROOT / "docs" / "structure-reviews"

FILES = {
    "iran": "ir-menschenrechtslage-2026.json",
    "ukraine": "un-ukraine-krieg-lagebild-2026.json",
}


def _load(key):
    path = DATASET_DIR / FILES[key]
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle), path.read_text(encoding="utf-8")


class WeltlageLagebildTests(unittest.TestCase):

    def test_dateien_existieren(self):
        for name in FILES.values():
            self.assertTrue((DATASET_DIR / name).is_file(), name)

    def test_iran_zaehlungen_und_verdict(self):
        data, _ = _load("iran")
        result = evaluate_structure(data)
        self.assertEqual("NEGATIVE_FINDING_PROBLEMS_BELEGT", result["verdict"])
        self.assertEqual(2, result["criteria_belegt"])
        self.assertEqual(2, result["criteria_problem_belegt"])
        self.assertEqual(3, result["criteria_ungeprueft"])
        self.assertEqual(
            sorted(["menschenrechtsvertraeglichkeit", "missbrauchsrisiken"]),
            result["problems"],
        )

    def test_iran_quellen_ohchr(self):
        data, _ = _load("iran")
        for kriterium in ("menschenrechtsvertraeglichkeit", "missbrauchsrisiken",
                          "transparenz", "alternativen_und_verbesserbarkeit"):
            self.assertIn(
                "https://www.ohchr.org/",
                data["criteria"][kriterium]["source"],
                kriterium,
            )
        self.assertIn("Verbrechen gegen die Menschlichkeit", data["criteria"]
                      ["menschenrechtsvertraeglichkeit"]["evidence"])

    def test_ukraine_zaehlungen_und_verdict(self):
        data, _ = _load("ukraine")
        result = evaluate_structure(data)
        self.assertEqual("NEGATIVE_FINDING_PROBLEMS_BELEGT", result["verdict"])
        self.assertEqual(3, result["criteria_belegt"])
        self.assertEqual(2, result["criteria_problem_belegt"])
        self.assertEqual(2, result["criteria_ungeprueft"])

    def test_ukraine_beidseitigkeit_verriegelt(self):
        data, text = _load("ukraine")
        menschenrechte = data["criteria"]["menschenrechtsvertraeglichkeit"]
        self.assertEqual(STATUS_PROBLEM, menschenrechte["status"])
        # Beidseitigkeit: russische UND ukrainische dokumentierte
        # Verstoesse muessen im Evidenz-Text benannt sein.
        self.assertIn("Russische Behoerden", menschenrechte["evidence"])
        self.assertIn("ukrainischen Mobilisierung", menschenrechte["evidence"])
        self.assertIn("BEIDSEITIG", data["note"])
        self.assertIn("COI", text)

    def test_ukraine_quellen_un_und_ohchr(self):
        data, _ = _load("ukraine")
        self.assertIn(
            "https://www.un.org/german/sites/default/files/2026-02/ares-es-11-10.pdf",
            data["criteria"]["gesellschaftlicher_nutzen"]["source"],
        )
        self.assertIn(
            "https://www.ohchr.org/en/statements-and-speeches/2026/03/",
            data["criteria"]["menschenrechtsvertraeglichkeit"]["source"],
        )
        self.assertIn(
            "https://www.ohchr.org/en/statements-and-speeches/2026/10/",
            data["criteria"]["menschenrechtsvertraeglichkeit"]["source"],
        )

    def test_nicht_geprueft_bleibt_ehrlich(self):
        for key in FILES:
            data, _ = _load(key)
            for name, entry in data["criteria"].items():
                if entry["status"] == STATUS_UNGEPRUEFT:
                    self.assertEqual("", entry["evidence"], (key, name))
                    self.assertEqual("", entry["source"], (key, name))
                    self.assertEqual("", entry["assessed_at"], (key, name))

    def test_keine_erfundenen_gesamtzahlen(self):
        # Nur die Zahlen der UN-Quellen duerfen vorkommen (1205 Kinder,
        # 17 Laender, 178 Zivilisten, 31 Provinzen); KEINE eigenen
        # Opferschaetzungen des V91.
        for key in FILES:
            _, text = _load(key)
            self.assertIn("NICHT GEPRUEFT", text, key)
            for verbot in ("Gesamtopferzahl", "geschätzte", "mindestens 1 Million"):
                self.assertNotIn(verbot, text, (key, verbot))

    def test_keine_phantom_begriffe(self):
        for key in FILES:
            _, text = _load(key)
            for phantom in ("V156", "UAPO 2.0", "PERFEKT L", "MASTER-DAEMON"):
                self.assertNotIn(phantom, text, (key, phantom))


if __name__ == "__main__":
    unittest.main()
