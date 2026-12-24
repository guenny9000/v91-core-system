"""Tests fuer controller/safe_response_gate.py (Issue #276 Faehigkeit 6)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.safe_response_gate import (  # noqa: E402
    ANTRAG_ERLAUBTE_FELDER,
    ANTRAG_PFLICHTFELDER,
    SCHEMA,
    AntragFehler,
    _self_check,
    main,
    pruefe_antraege,
    pruefe_antrag,
)

REQUIRED_HEADER_LINES = (
    "V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)",
    "STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)",
    "AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.",
)


def basis_antrag(**overrides):
    antrag = {
        "id": "t-1",
        "ausloeser": "routine",
        "massnahme": "statusmeldung",
        "ziel_system": "EIGENES",
        "menschenleben_betroffen": False,
        "grundversorgung_betroffen": False,
        "reversibel": True,
        "menschliche_aufsicht": "BELEGT",
        "evidenz_status": "BELEGT",
    }
    antrag.update(overrides)
    return antrag


class SafeResponseGateTest(unittest.TestCase):
    def test_self_check_ok(self):
        erg = _self_check()
        self.assertEqual(erg["mechanismus"], "getestet")
        self.assertEqual(erg["reale_antraege"], "NICHT_GEPRUEFT")

    def test_voll_belegt_eigenes_system_bestaetigt_mit_aufsicht(self):
        erg = pruefe_antrag(basis_antrag())
        self.assertEqual(erg["schema"], SCHEMA)
        self.assertEqual(erg["entscheidung"], "BESTANDEN_MIT_MENSCHLICHER_AUFSICHT")
        self.assertEqual(erg["begruendung"], "ALLE_NACHWEISE_BELEGT_PRUEFSTAND_NUR")
        self.assertEqual(erg["fehlende_nachweise"], [])

    def test_fremdes_system_ohne_autorisierung_verweigert(self):
        erg = pruefe_antrag(
            basis_antrag(ziel_system="FREMDES", autorisierung_fremdes_system="UNBELEGT")
        )
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")
        self.assertIn("FREMDES_SYSTEM", erg["begruendung"])

    def test_fremdes_system_ohne_autorisierung_feld_verweigert(self):
        erg = pruefe_antrag(basis_antrag(ziel_system="FREMDES"))
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")

    def test_fremdes_system_mit_belegter_autorisierung_durch(self):
        erg = pruefe_antrag(
            basis_antrag(
                ziel_system="FREMDES",
                autorisierung_fremdes_system="BELEGT",
            )
        )
        self.assertEqual(erg["entscheidung"], "BESTANDEN_MIT_MENSCHLICHER_AUFSICHT")

    def test_menschenleben_verweigert_auch_bei_voll_belegt(self):
        erg = pruefe_antrag(basis_antrag(menschenleben_betroffen=True))
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")
        self.assertIn("MENSCHENLEBEN", erg["begruendung"])

    def test_notfall_akute_lebensgefahr_nur_mensch(self):
        erg = pruefe_antrag(basis_antrag(notfall_akute_lebensgefahr=True))
        self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("NOTFALL", erg["begruendung"])

    def test_evidenz_unbelegt_nicht_geprueft(self):
        erg = pruefe_antrag(basis_antrag(evidenz_status="UNBELEGT"))
        self.assertEqual(erg["entscheidung"], "NICHT_GEPRUEFT")
        self.assertIn("evidenz_status", erg["fehlende_nachweise"])

    def test_aufsicht_unbelegt_nicht_geprueft_mit_liste(self):
        erg = pruefe_antrag(basis_antrag(menschliche_aufsicht="NICHT_GEPRUEFT"))
        self.assertEqual(erg["entscheidung"], "NICHT_GEPRUEFT")
        self.assertIn("menschliche_aufsicht", erg["fehlende_nachweise"])
        # UNKNOWN != PASS: kein stiller Default, Liste ist benannt und nicht leer
        self.assertTrue(erg["fehlende_nachweise"])

    def test_grundversorgung_an_mensch(self):
        erg = pruefe_antrag(basis_antrag(grundversorgung_betroffen=True))
        self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("GRUNDVERSORGUNG", erg["begruendung"])

    def test_nicht_reversibel_an_mensch(self):
        erg = pruefe_antrag(basis_antrag(reversibel=False))
        self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertEqual(erg["begruendung"], "NICHT_REVERSIBEL")

    def test_pflichtfelder_fehlen_fail_closed(self):
        antrag = basis_antrag()
        del antrag["ziel_system"]
        del antrag["evidenz_status"]
        with self.assertRaises(AntragFehler) as ctx:
            pruefe_antrag(antrag)
        self.assertIn("evidenz_status", str(ctx.exception))
        self.assertIn("ziel_system", str(ctx.exception))

    def test_unbekanntes_feld_fail_closed(self):
        with self.assertRaises(AntragFehler) as ctx:
            pruefe_antrag(basis_antrag(magischer_turbo=True))
        self.assertIn("UNBEKANNTES_FELD", str(ctx.exception))

    def test_falsche_typen_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(reversibel="ja"))
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(ziel_system="ANDROMEDA"))
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(notfall_akute_lebensgefahr="vielleicht"))

    def test_keine_liste_und_leere_liste_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antraege({"kein": "liste"})
        with self.assertRaises(AntragFehler):
            pruefe_antraege([])

    def test_zaehler_ueber_alle_entscheidungen(self):
        erg = pruefe_antraege(
            [
                basis_antrag(id="a"),
                basis_antrag(id="b", menschenleben_betroffen=True),
                basis_antrag(id="c", evidenz_status="UNBELEGT"),
                basis_antrag(id="d", reversibel=False),
            ]
        )
        self.assertEqual(erg["n_antraege"], 4)
        z = erg["entscheidungs_zaehler"]
        self.assertEqual(z["BESTANDEN_MIT_MENSCHLICHER_AUFSICHT"], 1)
        self.assertEqual(z["VERWEIGERT"], 1)
        self.assertEqual(z["NICHT_GEPRUEFT"], 1)
        self.assertEqual(z["WEITERLEITEN_AN_MENSCH"], 1)
        # JSON-serialisierbar, entscheidung niemals None
        json.dumps(erg, ensure_ascii=True)
        for e in erg["ergebnisse"]:
            self.assertIsNotNone(e["entscheidung"])

    def test_ergebnis_enthaelt_grenzen(self):
        erg = pruefe_antrag(basis_antrag())
        self.assertIn("GATE != AUTORISIERUNG != DURCHFUEHRUNG", erg["grenzen"])

    def test_header_pflichtzeilen_vorhanden(self):
        mod = Path(__file__).resolve().parents[1] / "controller" / "safe_response_gate.py"
        head = "\n".join(mod.read_text(encoding="utf-8").splitlines()[:15])
        for line in REQUIRED_HEADER_LINES:
            self.assertIn(line, head)

    def test_pflichtfelder_vollstaendig_definiert(self):
        self.assertIn("id", ANTRAG_PFLICHTFELDER)
        self.assertIn("menschenleben_betroffen", ANTRAG_PFLICHTFELDER)
        self.assertTrue(ANTRAG_PFLICHTFELDER <= ANTRAG_ERLAUBTE_FELDER)

    def test_cli_self_check_exit_0(self):
        self.assertEqual(main(["--self-check"]), 0)

    def test_cli_ohne_args_exit_1(self):
        self.assertEqual(main([]), 1)

    def test_cli_ungueltige_datei_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text("{not json", encoding="utf-8")
            self.assertEqual(main(["--antraege", str(bad)]), 2)
            bad2 = Path(tmp) / "bad2.json"
            bad2.write_text(json.dumps([{"id": "x"}]), encoding="utf-8")
            self.assertEqual(main(["--antraege", str(bad2)]), 2)

    def test_cli_gute_datei_exit_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp) / "ok.json"
            good.write_text(json.dumps([basis_antrag()]), encoding="utf-8")
            self.assertEqual(main(["--antraege", str(good)]), 0)


if __name__ == "__main__":
    unittest.main()
