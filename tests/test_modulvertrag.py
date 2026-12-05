"""Tests for the Modulvertrag-Registry (Issue #526, Schema v91.modulvertrag.v1).

All contract payloads are deterministic fakes (SYNTHETIC_TEST_DATA).
No network, no provider API, no credentials. Files only via tempfile.
The tests prove the VALIDATION GATE, not real module performance
(CLAIM != EVIDENCE, VERTRAG != ZWEITE_WAHRHEIT).
"""
from __future__ import annotations

import json
import pathlib
import tempfile
import unittest

from controller.modulvertrag import (
    ALLOWED_MODULE,
    SCHEMA_VERSION,
    ModulvertragError,
    lade_vertrag,
    validate_vertrag,
    _cli,
)


def basis_vertrag() -> dict:
    """Gueltiger Minimalvertrag (Messgroesse ohne Sensor: NICHT_GEPRUEFT)."""
    return {
        "schema_version": SCHEMA_VERSION,
        "vertrag_id": "modul-energie-test-1",
        "modul": "ENERGIE",
        "ziel": "Versorgungssicherheit und Wirkungsgrad",
        "messgroessen": [
            {
                "name": "e_nutz_kwh",
                "einheit": "kWh",
                "quelle": "NICHT_VERFUEGBAR",
                "status": "NICHT_GEPRUEFT",
                "messgrenze": "zaehler-vorort #101",
            }
        ],
        "kennzahl": {
            "name": "eta",
            "formel": "E_nutz / E_gesamt",
            "vergleichsregel": "nur bei gleicher Systemgrenze und Zeit-/Lastfenster",
        },
        "aktionen": "BETREIBER_AUTORISIERT",
        "uas_record": {
            "schema_version": "113.0.0",
            "action_ref": "uas://energie/test-1",
        },
        "items": [
            {
                "claim": "Kein Sensor angebunden, keine Messwerte vorhanden",
                "status": "NICHT GEPRÜFT",
                "evidence": [],
                "note": "UNKNOWN != PASS",
            }
        ],
    }


def schreibe_vertrag(data) -> pathlib.Path:
    with tempfile.NamedTemporaryFile(
        "w", suffix=".json", delete=False, encoding="utf-8"
    ) as handle:
        json.dump(data, handle, ensure_ascii=True)
        return pathlib.Path(handle.name)


class ValidateVertragTests(unittest.TestCase):
    def test_basis_vertrag_gueltig(self) -> None:
        ok, errors = validate_vertrag(basis_vertrag())
        self.assertTrue(ok, errors)

    def test_falsche_schema_version_abgelehnt(self) -> None:
        vertrag = basis_vertrag()
        vertrag["schema_version"] = "v91.modulvertrag.v0"
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("schema_version" in e for e in errors))

    def test_unbekanntes_modul_abgelehnt(self) -> None:
        vertrag = basis_vertrag()
        vertrag["modul"] = "WELTBEHERRSCHUNG"
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("modul" in e for e in errors))

    def test_alle_arbeitsauftrags_module_erlaubt(self) -> None:
        for modul in ALLOWED_MODULE:
            vertrag = basis_vertrag()
            vertrag["modul"] = modul
            ok, errors = validate_vertrag(vertrag)
            self.assertTrue(ok, [modul, errors])

    def test_wert_bei_nicht_verfuegbar_abgelehnt(self) -> None:
        vertrag = basis_vertrag()
        vertrag["messgroessen"][0]["wert"] = "12.5"
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("KEINE_FIKTIVEN_NACHWEISE" in e for e in errors))

    def test_ersatzmessung_bei_nicht_verfuegbar_abgelehnt(self) -> None:
        vertrag = basis_vertrag()
        vertrag["messgroessen"][0]["status"] = "VERFUEGBAR"
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("keine Ersatzmessung" in e for e in errors))

    def test_aktionen_nur_betreiber_autorisiert(self) -> None:
        vertrag = basis_vertrag()
        vertrag["aktionen"] = "AUTONOM"
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("BETREIBER_AUTORISIERT" in e for e in errors))

    def test_uas_referenz_verlangt_113(self) -> None:
        vertrag = basis_vertrag()
        vertrag["uas_record"]["schema_version"] = "112.0.0"
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("113.0.0" in e for e in errors))

    def test_uas_referenz_form_pruefung(self) -> None:
        vertrag = basis_vertrag()
        vertrag["uas_record"]["action_ref"] = "http://irgendwas"
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("action_ref" in e for e in errors))

    def test_belegt_ohne_evidenz_verweigert(self) -> None:
        vertrag = basis_vertrag()
        vertrag["items"][0] = {
            "claim": "eta = 0.81 gemessen",
            "status": "BELEGT",
            "evidence": [],
        }
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("BELEGT" in e for e in errors))

    def test_belegt_mit_ledger_referenz_gueltig(self) -> None:
        vertrag = basis_vertrag()
        vertrag["items"][0] = {
            "claim": "Ledger-Referenz existiert",
            "status": "BELEGT",
            "evidence": ["ledger::energy-charts-seq-12"],
        }
        ok, errors = validate_vertrag(vertrag)
        self.assertTrue(ok, errors)

    def test_fehlendes_pflichtfeld(self) -> None:
        vertrag = basis_vertrag()
        del vertrag["kennzahl"]
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("kennzahl" in e for e in errors))

    def test_unbekanntes_feld_abgelehnt(self) -> None:
        vertrag = basis_vertrag()
        vertrag["geheimroute"] = "x"
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)
        self.assertTrue(any("geheimroute" in e for e in errors))

    def test_leere_messgroessenliste_abgelehnt(self) -> None:
        vertrag = basis_vertrag()
        vertrag["messgroessen"] = []
        ok, errors = validate_vertrag(vertrag)
        self.assertFalse(ok)

    def test_kein_objekt_abgelehnt(self) -> None:
        ok, errors = validate_vertrag([1, 2, 3])
        self.assertFalse(ok)


class LadeVertragTests(unittest.TestCase):
    def test_datei_gueltig(self) -> None:
        pfad = schreibe_vertrag(basis_vertrag())
        ok, errors = lade_vertrag(pfad)
        self.assertTrue(ok, errors)
        pfad.unlink()

    def test_datei_kein_json(self) -> None:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".json", delete=False, encoding="utf-8"
        ) as handle:
            handle.write("kein json {")
        pfad = pathlib.Path(handle.name)
        ok, errors = lade_vertrag(pfad)
        self.assertFalse(ok)
        self.assertTrue(any("JSON" in e for e in errors))
        pfad.unlink()

    def test_datei_fehlend(self) -> None:
        ok, errors = lade_vertrag(pathlib.Path("/nicht/vorhanden/vertrag.json"))
        self.assertFalse(ok)
        self.assertTrue(any("nicht lesbar" in e for e in errors))


class CliTests(unittest.TestCase):
    def test_cli_check_gueltig_exit_0(self) -> None:
        pfad = schreibe_vertrag(basis_vertrag())
        self.assertEqual(_cli(["--check", str(pfad)]), 0)
        pfad.unlink()

    def test_cli_check_ungueltig_exit_1(self) -> None:
        vertrag = basis_vertrag()
        vertrag["aktionen"] = "AUTONOM"
        pfad = schreibe_vertrag(vertrag)
        self.assertEqual(_cli(["--check", str(pfad)]), 1)
        pfad.unlink()

    def test_cli_falscher_aufruf_exit_2(self) -> None:
        self.assertEqual(_cli(["--check"]), 2)
        self.assertEqual(_cli([]), 2)

    def test_cli_nur_lesend(self) -> None:
        pfad = schreibe_vertrag(basis_vertrag())
        vorher = pfad.read_text(encoding="utf-8")
        _cli(["--check", str(pfad)])
        self.assertEqual(pfad.read_text(encoding="utf-8"), vorher)
        pfad.unlink()


class ErrorTests(unittest.TestCase):
    def test_modulvertrag_error_ist_value_error(self) -> None:
        self.assertTrue(issubclass(ModulvertragError, ValueError))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()


class DocPinTests(unittest.TestCase):
    """Pinnen die drei Vertraege in docs/V91-MODULVERTRAEGE-20261205.md."""

    DOC = pathlib.Path("docs/V91-MODULVERTRAEGE-20261205.md")

    @classmethod
    def _bloecke(cls) -> list:
        text = cls.DOC.read_text(encoding="utf-8")
        import re

        return [
            json.dumps(json.loads(block))
            for block in re.findall(r"```json\n(.*?)```", text, re.S)
        ]

    @classmethod
    def setUpClass(cls) -> None:
        if not cls.DOC.exists():
            raise unittest.SkipTest(
                "Doku-Datei im lokalen Baum nicht vorhanden (CI prueft bindend)"
            )

    def test_drei_vertraege_und_alle_gueltig(self) -> None:
        bloecke = self._bloecke()
        self.assertEqual(len(bloecke), 3)
        module = []
        for block in bloecke:
            ok, errors = validate_vertrag(json.loads(block))
            self.assertTrue(ok, errors)
            module.append(json.loads(block)["modul"])
        self.assertEqual(sorted(module), ["DIGITAL", "ENERGIE", "KREISLAUF"])

    def test_unbelegte_messgroessen_bleiben_nicht_geprueft(self) -> None:
        for block in self._bloecke():
            vertrag = json.loads(block)
            for messgroesse in vertrag["messgroessen"]:
                if messgroesse["quelle"] == "NICHT_VERFUEGBAR":
                    self.assertIn(messgroesse["status"], ("NICHT_VERFUEGBAR", "NICHT_GEPRUEFT"))

    def test_keine_zahlenfelder_in_vertraegen(self) -> None:
        for block in self._bloecke():
            vertrag = json.loads(block)
            for messgroesse in vertrag["messgroessen"]:
                self.assertNotIn("wert", messgroesse)
