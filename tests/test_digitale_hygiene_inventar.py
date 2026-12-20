"""Tests fuer das digitale-Hygiene-Inventar (Issue #276, Faehigkeit 1).

Self-contained: keine Netz-, keine Datei-Ressourcen ausserhalb
tempfile/eigener Erzeugung (Dauerregel aus Abschluss 26).
"""
import json
import pathlib
import tempfile
import unittest

from controller.digitale_hygiene_inventar import (
    BEWERTUNGSFELDER,
    InventarFehler,
    bewerte_inventar,
    main,
    _self_check,
)


def _voll(id="x", kat="SOFTWARE", **extra):
    eintrag = {
        "id": id,
        "kategorie": kat,
        "evidenz_status": "BELEGT",
        "end_of_life_datum": False,
        "wartungslast": "NIEDRIG",
        "abhaengigkeiten_aktiv": True,
        "notfall_oder_gesundheit": False,
        "migration_verfuegbar": True,
        "rollback_verfuegbar": True,
    }
    eintrag.update(extra)
    return eintrag


class TestValidierung(unittest.TestCase):
    def test_keine_liste_fail_closed(self):
        with self.assertRaises(InventarFehler):
            bewerte_inventar({"id": "x"})

    def test_leere_liste_fail_closed(self):
        with self.assertRaises(InventarFehler):
            bewerte_inventar([])

    def test_pfli_und_unknown_ignoriert_feld(self):
        with self.assertRaises(InventarFehler):
            bewerte_inventar([{"id": "a", "kategorie": "SOFTWARE", "evidenz_status": "BELEGT", "port": 8080}])

    def test_unbekannte_kategorie_fail_closed(self):
        with self.assertRaises(InventarFehler):
            bewerte_inventar([_voll(kat="PORT")])

    def test_unbekannte_evidenz_fail_closed(self):
        with self.assertRaises(InventarFehler):
            bewerte_inventar([_voll(evidenz_status="VERMUTET")])


class TestKlassifikation(unittest.TestCase):
    def test_supported_bei_vollstaendigen_belegten_angaben(self):
        r = bewerte_inventar([_voll()])
        self.assertEqual(r["bewertungen"][0]["lebenszyklus"], "SUPPORTED")

    def test_unknown_statt_default_bei_luecke(self):
        r = bewerte_inventar([{"id": "a", "kategorie": "DIENST", "evidenz_status": "UNBELEGT"}])
        self.assertEqual(r["bewertungen"][0]["lebenszyklus"], "NICHT_GEPRUEFT")
        self.assertEqual(
            r["bewertungen"][0]["begruendung"], "UNVOLLSTAENDIGE_ANGABEN"
        )

    def test_eol_mit_migration_und_rollback_replace(self):
        r = bewerte_inventar([_voll(end_of_life_datum=True)])
        self.assertEqual(r["bewertungen"][0]["lebenszyklus"], "REPLACE")

    def test_eol_ohne_migration_nicht_geprueft(self):
        r = bewerte_inventar([_voll(end_of_life_datum=True, migration_verfuegbar=False)])
        self.assertEqual(r["bewertungen"][0]["lebenszyklus"], "NICHT_GEPRUEFT")
        self.assertEqual(r["bewertungen"][0]["begruendung"], "EOL_OHNE_MIGRATIONSPLAN")

    def test_eol_ohme_rollback_nicht_geprueft(self):
        r = bewerte_inventar([_voll(end_of_life_datum=True, rollback_verfuegbar=False)])
        self.assertEqual(r["bewertungen"][0]["lebenszyklus"], "NICHT_GEPRUEFT")
        self.assertEqual(r["bewertungen"][0]["begruendung"], "EOL_OHNE_ROLLBACK")

    def test_notfall_oder_gesundheit_nie_retire(self):
        r = bewerte_inventar(
            [_voll(notfall_oder_gesundheit=True, wartungslast="HOCH", abhaengigkeiten_aktiv=False)]
        )
        self.assertEqual(r["bewertungen"][0]["lebenszyklus"], "SUPPORTED")
        self.assertIn("NOTFALL_ODER_GESUNDHEIT", r["bewertungen"][0]["begruendung"])

    def test_hohe_wartungslast_ohne_abhaengigkeiten_retire(self):
        r = bewerte_inventar([_voll(wartungslast="HOCH", abhaengigkeiten_aktiv=False)])
        self.assertEqual(r["bewertungen"][0]["lebenszyklus"], "RETIRE")

    def test_zaehler_summe_gleich_n(self):
        r = bewerte_inventar([_voll(), _voll(end_of_life_datum=True), _voll(kat="DIENST", evidenz_status="NICHT_GEPRUEFT")])
        self.assertEqual(sum(r["lebenszyklus_zaehler"].values()), r["n_eintraege"])


class TestGrenzenUndCLI(unittest.TestCase):
    def test_grenzen_im_ergebnis_dokumentiert(self):
        r = bewerte_inventar([_voll()])
        self.assertIn("KLASSIFIKATION != EINGRIFF", " ".join(r["grenzen"]))
        self.assertIn("INVENTAR != GESCANNTE_REALITAET", " ".join(r["grenzen"]))

    def test_bewertungsfelder_abcde_bug_sonde(self):
        # BEWERTUNGSFELDER muss die sechs bewertbaren Felder enthalten
        self.assertEqual(
            sorted(BEWERTUNGSFELDER),
            [
                "abhaengigkeiten_aktiv",
                "end_of_life_datum",
                "migration_verfuegbar",
                "notfall_oder_gesundheit",
                "rollback_verfuegbar",
                "wartungslast",
            ],
        )

    def test_cli_self_check_exit_0(self):
        self.assertEqual(main(["--self-check"]), 0)
        ergebnis = _self_check()
        self.assertEqual(ergebnis["reale_bestandsliste"], "NICHT_GEPRUEFT")

    def test_cli_ohne_argumente_exit_1(self):
        self.assertEqual(main([]), 1)

    def test_cli_datei_runde(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "inv.json"
            p.write_text(json.dumps([_voll(), _voll(id="y", kat="FIRMWARE")]), encoding="utf-8")
            self.assertEqual(main(["--inventory", str(p)]), 0)
            schlecht = pathlib.Path(tmp) / "schlecht.json"
            schlecht.write_text(json.dumps([{"id": "z"}]), encoding="utf-8")
            self.assertEqual(main(["--inventory", str(schlecht)]), 2)


if __name__ == "__main__":
    unittest.main()
