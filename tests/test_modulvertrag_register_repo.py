"""
Tests fuer das REPO-RESIDENTE Modulvertrag-Register (Issue #526, AK 3).

Anders als tests/test_modulvertrag.py und
tests/test_modulvertrag_register.py (tempfile-Fixtures, Register-Gate)
verriegeln diese Tests die ECHTEN Vertragsdateien unter modulvertraege/
gegen den Kanon-Loader controller/modulvertrag.py und gegen die Doku
docs/V91-MODULVERTRAEGE-20261205.md. Sie erfuellen Akzeptanzkriterium 3
aus Issue #526 maschinenpruefbar je Bereich: gueltige, fehlende,
veraltete und widerspruechliche Daten.

Grenzen (ehrlich):
- REGISTER_OK != BETRIEB: ein gueltiger Vertrag nimmt KEIN Modul in
  Betrieb (SCRIPTED != RUNNING, DOKUMENTIERT != IMPLEMENTIERT).
- Die Tests pruefen FORM und KONSISTENZ, nicht reale Messungen
  (SENSOR != ANGABE, UNKNOWN != PASS, NICHT_VERFUEGBAR != NULLMESSUNG).
- Kein Netz, keine Provider-Dienste, kein Schreiben ausserhalb eigenem
  Erzeugnis (mutierte Kopien bleiben im Speicher, KEIN tempfile noetig).
"""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from controller.modulvertrag import (  # noqa: E402
    ALLOWED_MODULE,
    SCHEMA_VERSION,
    UAS_SCHEMA_REF_REQUIRED,
    _cli,
    pruefe_register,
    validate_vertrag,
)
from v99.filter.source_quality import _is_valid_reference  # noqa: E402

REGISTER_DIR = REPO_ROOT / "modulvertraege"
DOKU_PFAD = REPO_ROOT / "docs" / "V91-MODULVERTRAEGE-20261205.md"


def _lade_alle() -> dict:
    vertraege: dict = {}
    for datei in sorted(REGISTER_DIR.glob("*.json")):
        vertraege[datei.name] = json.loads(datei.read_text(encoding="utf-8"))
    return vertraege


class RegisterIntegrationTests(unittest.TestCase):
    """ECHTES Register im Repo (kein tempfile): Kanon-Loader gegen Bestand."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.ok, cls.errors, cls.abdeckung = pruefe_register(REGISTER_DIR)
        cls.vertraege = _lade_alle()

    def test_register_gueltig_und_abdeckung_vollstaendig(self) -> None:
        self.assertTrue(self.ok, msg=str(self.errors))
        self.assertEqual(self.errors, [])
        self.assertEqual(self.abdeckung["module_gefunden"], sorted(ALLOWED_MODULE))
        self.assertEqual(self.abdeckung["module_fehlend"], [])
        self.assertEqual(set(self.abdeckung["dateien"].values()), {True})

    def test_je_modul_genau_ein_vertrag(self) -> None:
        module = [v["modul"] for v in self.vertraege.values()]
        self.assertEqual(sorted(module), sorted(ALLOWED_MODULE))
        ids = [v["vertrag_id"] for v in self.vertraege.values()]
        self.assertEqual(len(ids), len(set(ids)), msg="vertrag_id-Duplikat im Register")

    def test_doku_und_dateien_zeigen_gleiche_vertrag_ids(self) -> None:
        """Pin Doku <-> Dateien: stilles Auseinanderdriften wird Rot."""
        self.assertTrue(DOKU_PFAD.is_file(), msg="Modulvertrag-Doku fehlt")
        doku = DOKU_PFAD.read_text(encoding="utf-8")
        for vertrag in self.vertraege.values():
            self.assertIn(vertrag["vertrag_id"], doku)

    def test_fehlende_daten_bleiben_ehrlich(self) -> None:
        """AK 3 'fehlende Daten': je Vertrag mind. eine Messgroesse ohne
        Quelle; KEIN Vertrag traegt ein Zahlenfeld (KEINE_FIKTIVEN_NACHWEISE);
        ungepruefte Items bleiben ohne Evidenz."""
        for name, vertrag in self.vertraege.items():
            ohne_quelle = [
                m for m in vertrag["messgroessen"]
                if m.get("quelle") == "NICHT_VERFUEGBAR"
            ]
            self.assertTrue(
                ohne_quelle,
                msg=name + ": kein ehrliches NICHT_VERFUEGBAR gefunden",
            )
            for messgroesse in vertrag["messgroessen"]:
                self.assertNotIn("wert", messgroesse, msg=name)
            for item in vertrag["items"]:
                if item.get("status") in ("NICHT GEPRÜFT", "UNKNOWN"):
                    self.assertEqual(item.get("evidence"), [], msg=name)

    def test_belegt_nur_mit_strukturgueltiger_evidenz(self) -> None:
        """AK 3 'gueltige Daten': BELEGT verlangt Evidenz-Referenzen, die
        der Kanon-Referenzpruefung standhalten (CLAIM != EVIDENCE)."""
        for name, vertrag in self.vertraege.items():
            for item in vertrag["items"]:
                if item.get("status") == "BELEGT":
                    eintraege = item.get("evidence") or []
                    self.assertTrue(eintraege, msg=name + ": BELEGT ohne Evidenz")
                    for eintrag in eintraege:
                        self.assertTrue(
                            _is_valid_reference(eintrag),
                            msg=name + ": ungueltige Evidenz-Referenz " + str(eintrag),
                        )

    def test_aktionen_und_uas_referenz_verriegelt(self) -> None:
        """AKTION != AUTONOM; Verweis auf UAS 113.0.0 bleibt Pflicht."""
        for name, vertrag in self.vertraege.items():
            self.assertEqual(vertrag["aktionen"], "BETREIBER_AUTORISIERT", msg=name)
            uas = vertrag["uas_record"]
            self.assertEqual(uas["schema_version"], UAS_SCHEMA_REF_REQUIRED, msg=name)
            self.assertTrue(
                uas["action_ref"].startswith(("uas://", "docs/")),
                msg=name + ": action_ref ohne Kanon-Präfix",
            )

    def test_cli_register_check_exit_null(self) -> None:
        self.assertEqual(_cli(["--check", str(REGISTER_DIR)]), 0)


class FailClosedSondenTests(unittest.TestCase):
    """AK 3 'veraltete' und 'widerspruechliche Daten': die ECHTEN Vertraege
    als Basis, mutiert NUR im Speicher (KEIN Schreiben, kein tempfile)."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.basis = _lade_alle()["energie.json"]

    def test_veraltete_schema_version_fail_closed(self) -> None:
        veraltet = copy.deepcopy(self.basis)
        veraltet["schema_version"] = "v91.modulvertrag.v0-alt"
        ok, errors = validate_vertrag(veraltet)
        self.assertFalse(ok)
        self.assertTrue(any("schema_version" in e for e in errors))

    def test_widerspruechliche_quelle_status_fail_closed(self) -> None:
        widerspruch = copy.deepcopy(self.basis)
        widerspruch["messgroessen"][0]["status"] = "VERFUEGBAR"  # quelle bleibt NICHT_VERFUEGBAR
        ok, errors = validate_vertrag(widerspruch)
        self.assertFalse(ok)
        self.assertTrue(any("keine Ersatzmessung" in e for e in errors))

    def test_belegt_ohne_evidenz_fail_closed(self) -> None:
        behauptung = copy.deepcopy(self.basis)
        behauptung["items"][0]["evidence"] = []
        ok, errors = validate_vertrag(behauptung)
        self.assertFalse(ok)
        self.assertTrue(any("BELEGT" in e for e in errors))

    def test_fiktives_zahlenfeld_fail_closed(self) -> None:
        fiktiv = copy.deepcopy(self.basis)
        fiktiv["messgroessen"][0]["wert"] = 123.4
        ok, errors = validate_vertrag(fiktiv)
        self.assertFalse(ok)
        self.assertTrue(any("KEINE_FIKTIVEN_NACHWEISE" in e for e in errors))

    def test_schema_version_ist_dokumentierter_kanon(self) -> None:
        self.assertEqual(SCHEMA_VERSION, "v91.modulvertrag.v1")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
