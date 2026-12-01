"""
Tests: docs/structure-reviews/ Agentenbericht-Lagebild 01.12.2026
(vier Datensaetze zu den Prioritaeten Energie/Netzausbau,
Subventions-/Finanztransparenz, Pecunia-Ermittlungen,
Luftfahrt-Hybridelektro des vom Betreiber uebermittelten
Agentenberichts).

Doku-pinnende Tests: Jeder Datensatz existiert, besteht den
echten Validator (controller.structure_review.evaluate_structure)
und traegt die erwarteten Quellen-URLs sowie BELEGT/
PROBLEM_BELEGT/NICHT_GEPRUEFT-Zaehlungen. Ehrlichkeits-Sonden:
NICHT GEPRUEFT gebliebene Fremdbericht-Zahlen (52 Mrd EUR,
rund 200 Mrd USD Kerosin) werden NICHT als BELEGT uebernommen
und haben KEINE erfundene Evidenz (KEIN 0-Ersatz); Phantom-
Begriffe (V156) tauchen nicht auf. BELEGT ist eine belegte
Einschaetzung, keine unabhaengige Bestaetigung.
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
    "grids": "eu-grids-package-netzausbau-2026.json",
    "rechnungshof": "de-rechnungshof-subventionsabbau-2026.json",
    "pecunia": "eu-pecunia-geldwaesche-ermittlungen-2026.json",
    "luftfahrt": "global-luftfahrt-hybridelektro-2026.json",
}


def _load(key):
    path = DATASET_DIR / FILES[key]
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle), path.read_text(encoding="utf-8")


class AgentenberichtLagebildTests(unittest.TestCase):

    def test_dateien_existieren(self):
        for name in FILES.values():
            self.assertTrue((DATASET_DIR / name).is_file(), name)

    def test_grids_package_zaehlungen(self):
        data, _ = _load("grids")
        result = evaluate_structure(data)
        self.assertEqual("REVIEW_REQUIRED_UNGEPRUEFTE_KRITERIEN", result["verdict"])
        self.assertEqual(5, result["criteria_belegt"])
        self.assertEqual(0, result["criteria_problem_belegt"])
        self.assertEqual(2, result["criteria_ungeprueft"])
        self.assertIn(
            "https://www.consilium.europa.eu/",
            data["criteria"]["gesellschaftlicher_nutzen"]["source"],
        )
        self.assertIn("8,2 GWh", data["criteria"]["gesellschaftlicher_nutzen"]["evidence"])

    def test_rechnungshof_problem_belegt(self):
        data, _ = _load("rechnungshof")
        result = evaluate_structure(data)
        self.assertEqual("NEGATIVE_FINDING_PROBLEMS_BELEGT", result["verdict"])
        self.assertEqual(2, result["criteria_problem_belegt"])
        self.assertIn(
            "17 Mrd EUR",
            data["criteria"]["gesellschaftlicher_nutzen"]["evidence"],
        )
        self.assertIn("52", data["note"])  # Fremdbericht-Zahl bleibt NICHT GEPRUEFT
        self.assertIn("NICHT GEPRUEFT", data["note"])

    def test_pecunia_quellen(self):
        data, _ = _load("pecunia")
        result = evaluate_structure(data)
        self.assertEqual("NEGATIVE_FINDING_PROBLEMS_BELEGT", result["verdict"])
        self.assertEqual(1, result["criteria_problem_belegt"])
        self.assertIn(
            "https://www.zoll.de/",
            data["criteria"]["gesellschaftlicher_nutzen"]["source"],
        )

    def test_luftfahrt_kerosin_bleibt_nicht_geprueft(self):
        data, _ = _load("luftfahrt")
        result = evaluate_structure(data)
        kosten = data["criteria"]["kosten_und_ressourcenverbrauch"]
        self.assertEqual(STATUS_UNGEPRUEFT, kosten["status"])
        self.assertEqual("", kosten["evidence"])  # KEIN 0-Ersatz, KEINE erfundene Zahl
        self.assertEqual(4, result["criteria_belegt"])
        self.assertIn("NASA", data["criteria"]["transparenz"]["evidence"])
        self.assertIn("200 Mrd USD", data["note"])

    def test_keine_phantom_begriffe(self):
        for key in FILES:
            _, text = _load(key)
            for phantom in ("V156", "UAPO 2.0", "PERFEKT L"):
                self.assertNotIn(phantom, text, key)

    def test_nicht_geprueft_ohne_erfundene_evidenz(self):
        for key in FILES:
            data, _ = _load(key)
            for name, entry in data["criteria"].items():
                if entry["status"] == STATUS_UNGEPRUEFT:
                    self.assertEqual("", entry["evidence"], (key, name))

    def test_belegt_eintraege_vollstaendig(self):
        for key in FILES:
            data, _ = _load(key)
            for name, entry in data["criteria"].items():
                if entry["status"] in (STATUS_BELEGT, STATUS_PROBLEM):
                    self.assertTrue(entry["evidence"].strip(), (key, name))
                    self.assertTrue(entry["source"].strip(), (key, name))
                    self.assertTrue(entry["assessed_at"].strip(), (key, name))

    def test_assessor_und_struktur_id(self):
        for key in FILES:
            data, _ = _load(key)
            self.assertTrue(data["assessor"].startswith("v91_session_2026-12-01"))
            self.assertTrue(data["structure_id"].strip())


if __name__ == "__main__":
    unittest.main()
