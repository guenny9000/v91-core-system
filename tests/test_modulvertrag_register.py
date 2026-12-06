"""Tests for the Modulvertrag register hardening (Issue #526, Vorbild IKR #743).

All contract payloads are deterministic fakes (SYNTHETIC_TEST_DATA).
No network, no provider API, no credentials. Files only via tempfile.
The tests prove the REGISTER GATE (global vertrag_id uniqueness and
honest module coverage), not real module performance
(CLAIM != EVIDENCE, VERTRAG != ZWEITE_WAHRHEIT, NICHT_GEFUNDEN != FEHLER).
"""
from __future__ import annotations

import json
import pathlib
import tempfile
import unittest

from controller.modulvertrag import (
    ALLOWED_MODULE,
    pruefe_register,
    _cli,
)


def _vertrag(vertrag_id: str, modul: str) -> dict:
    """Gueltiger Minimalvertrag (Messgroesse ohne Sensor: NICHT_GEPRUEFT)."""
    return {
        "schema_version": "v91.modulvertrag.v1",
        "vertrag_id": vertrag_id,
        "modul": modul,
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
            "action_ref": "uas://modul/" + vertrag_id,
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


def _schreibe(verzeichnis: pathlib.Path, name: str, vertrag: dict) -> pathlib.Path:
    pfad = verzeichnis / name
    pfad.write_text(json.dumps(vertrag, ensure_ascii=False), encoding="utf-8")
    return pfad


class PruefeRegisterTests(unittest.TestCase):
    def test_leeres_verzeichnis_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ok, errors, _ = pruefe_register(pathlib.Path(tmp))
            self.assertFalse(ok)
            self.assertTrue(any("keine Vertragsdateien" in e for e in errors))

    def test_kein_verzeichnis_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pfad = pathlib.Path(tmp) / "gibtsnicht"
            ok, errors, _ = pruefe_register(pfad)
            self.assertFalse(ok)
            self.assertTrue(any("kein Verzeichnis" in e for e in errors))

    def test_gueltiges_register_und_abdeckung(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            for modul in ALLOWED_MODULE:
                _schreibe(basis, modul.lower() + ".json", _vertrag("mv-" + modul, modul))
            ok, errors, abdeckung = pruefe_register(basis)
            self.assertTrue(ok, errors)
            self.assertEqual(abdeckung["module_gefunden"], sorted(ALLOWED_MODULE))
            self.assertEqual(abdeckung["module_fehlend"], [])
            self.assertEqual(set(abdeckung["dateien"].values()), {True})

    def test_fehlende_module_ehrlich_kein_fehler(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            _schreibe(basis, "energie.json", _vertrag("mv-energie", "ENERGIE"))
            ok, errors, abdeckung = pruefe_register(basis)
            self.assertTrue(ok, errors)
            self.assertEqual(abdeckung["module_gefunden"], ["ENERGIE"])
            self.assertEqual(abdeckung["module_fehlend"], ["DIGITAL", "KREISLAUF"])

    def test_duplikat_vertrag_id_global_fail_closed(self) -> None:
        """Kern-Haertung: Duplikate in NICHT benachbarten Dateien werden
        verweigert, nicht still akzeptiert (KEINE_STUMME_KORREKTUR)."""
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            _schreibe(basis, "a-energie.json", _vertrag("mv-doppelt", "ENERGIE"))
            _schreibe(basis, "z-kreislauf.json", _vertrag("mv-doppelt", "KREISLAUF"))
            ok, errors, _ = pruefe_register(basis)
            self.assertFalse(ok)
            self.assertTrue(any("vertrag_id-Duplikat" in e for e in errors))
            self.assertTrue(any("KEINE_STUMME_KORREKTUR" in e for e in errors))

    def test_duplikat_in_drei_dateien_genau_ein_fehlerpaar(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            for name, modul in (("a.json", "ENERGIE"), ("b.json", "DIGITAL"), ("c.json", "KREISLAUF")):
                _schreibe(basis, name, _vertrag("mv-dreifach", modul))
            ok, errors, _ = pruefe_register(basis)
            self.assertFalse(ok)
            self.assertTrue(sum("vertrag_id-Duplikat" in e for e in errors) >= 2)

    def test_ungueltiger_vertrag_im_register_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            _schreibe(basis, "energie.json", _vertrag("mv-energie", "ENERGIE"))
            (basis / "kaputt.json").write_text("{ kein json", encoding="utf-8")
            ok, errors, abdeckung = pruefe_register(basis)
            self.assertFalse(ok)
            self.assertTrue(any("kaputt.json" in e for e in errors))
            self.assertFalse(abdeckung["dateien"]["kaputt.json"])
            self.assertTrue(abdeckung["dateien"]["energie.json"])

    def test_nicht_json_dateien_werden_ignoriert(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            _schreibe(basis, "energie.json", _vertrag("mv-energie", "ENERGIE"))
            (basis / "notiz.txt").write_text("kein vertrag", encoding="utf-8")
            ok, errors, abdeckung = pruefe_register(basis)
            self.assertTrue(ok, errors)
            self.assertNotIn("notiz.txt", abdeckung["dateien"])

    def test_register_nur_lesend(self) -> None:
        """NUR LESSEND: Dateiinhalte bleiben nach der Pruefung unveraendert."""
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            pfad = _schreibe(basis, "energie.json", _vertrag("mv-energie", "ENERGIE"))
            vorher = pfad.read_text(encoding="utf-8")
            ok, _, _ = pruefe_register(basis)
            self.assertTrue(ok)
            self.assertEqual(pfad.read_text(encoding="utf-8"), vorher)


class RegisterCliTests(unittest.TestCase):
    def test_cli_verzeichnis_gueltig_exit_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            _schreibe(basis, "energie.json", _vertrag("mv-energie", "ENERGIE"))
            self.assertEqual(_cli(["--check", str(basis)]), 0)

    def test_cli_verzeichnis_duplikat_exit_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            basis = pathlib.Path(tmp)
            _schreibe(basis, "a.json", _vertrag("mv-doppelt", "ENERGIE"))
            _schreibe(basis, "b.json", _vertrag("mv-doppelt", "KREISLAUF"))
            self.assertEqual(_cli(["--check", str(basis)]), 1)

    def test_cli_einzeldatei_unveraendert_exit_0(self) -> None:
        """Rueckwaertstreue: der bestehende Einzeldatei-Pfad bleibt intakt."""
        with tempfile.TemporaryDirectory() as tmp:
            pfad = _schreibe(pathlib.Path(tmp), "energie.json", _vertrag("mv-energie", "ENERGIE"))
            self.assertEqual(_cli(["--check", str(pfad)]), 0)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
