"""Tests fuer controller/deeskalation_kommunikation.py (Issue #899).

Akzeptanzkriterien aus dem Lernblock AGATHON_DEESKALATION_KOMMUNIKATION_V1:
Mehrdeutigkeit wird nicht automatisch umgeschrieben, keine
Bedeutungsverschiebung, sachliche Kritik und reale Gefahren werden
nicht weichgezeichnet, Sicherheits- und Rechte-Grenzen fail-closed.
"""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.deeskalation_kommunikation import (  # noqa: E402
    ANTRAG_ERLAUBTE_FELDER,
    ANTRAG_PFLICHTFELDER,
    GRENZEN,
    SCHEMA,
    AntragFehler,
    _self_check,
    main,
    pruefe_antrag,
    pruefe_antraege,
)
from controller import deeskalation_kommunikation as modul  # noqa: E402

REQUIRED_HEADER_LINES = (
    "V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)",
    "STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)",
    "AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.",
)


def basis_antrag(**overrides):
    antrag = {
        "id": "t-1",
        "original_text": "Die Messung widerspricht der Annahme.",
        "aussage_status": "BELEGT",
        "mehrdeutig": False,
        "eskalationsmuster": [],
        "schutzinteressen_betroffen": False,
        "akute_gefahr": False,
        "legitime_kritik": True,
        "externes_system": False,
        "autorisierung_extern": "NICHT_GEPRUEFT",
    }
    antrag.update(overrides)
    return antrag


def vorschlag_antrag(**overrides):
    antrag = basis_antrag(
        eskalationsmuster=["PAUSCHALE_ZUSCHREIBUNG"],
        alternativ_vorschlag="Diese konkrete Aussage ist zu pruefen.",
        sinn_erhalten=True,
        fakten_erhalten=True,
        risiken_erhalten=True,
    )
    antrag.update(overrides)
    return antrag


class DeeskalationKommunikationTest(unittest.TestCase):
    def test_self_check_ok(self):
        erg = _self_check()
        self.assertEqual(erg["mechanismus"], "getestet")
        self.assertEqual(erg["reale_messungen"], "NICHT_GEPRUEFT")
        self.assertEqual(erg["fehler"], [])

    def test_modul_traegt_agathon_header(self):
        doc = modul.__doc__ or ""
        kopf = "\n".join(doc.splitlines()[:15])
        for zeile in REQUIRED_HEADER_LINES:
            self.assertIn(zeile, kopf)

    def test_sachliche_kritik_kein_bedarf_nicht_weichgezeichnet(self):
        erg = pruefe_antrag(basis_antrag())
        self.assertEqual(erg["schema"], SCHEMA)
        self.assertEqual(erg["entscheidung"], "KEIN_BEDARF")
        self.assertIsNone(erg["vorschlag"])
        self.assertTrue(erg["original_unveraendert"])

    def test_mehrdeutigkeit_nachfragen_kein_umschreiben(self):
        erg = pruefe_antrag(
            basis_antrag(mehrdeutig=True, alternativ_vorschlag="Irgendwas.")
        )
        self.assertEqual(erg["entscheidung"], "NACHFRAGEN")
        self.assertIsNone(erg["vorschlag"])

    def test_mehrdeutigkeit_mit_muster_weiter_nachfragen(self):
        erg = pruefe_antrag(
            basis_antrag(mehrdeutig=True, eskalationsmuster=["ZUSSPITZUNG"])
        )
        self.assertEqual(erg["entscheidung"], "NACHFRAGEN")

    def test_muster_ohne_vorschlag_nur_feststellung(self):
        erg = pruefe_antrag(
            basis_antrag(eskalationsmuster=["BESCHIMPUNG", "KATASTROPHISIERUNG"])
        )
        self.assertEqual(erg["entscheidung"], "DEESKALATIONS_BEDARF")
        self.assertEqual(
            erg["eskalationsmuster"], ["BESCHIMPUNG", "KATASTROPHISIERUNG"]
        )
        self.assertIsNone(erg["vorschlag"])

    def test_vorschlag_mit_allen_nachweisen_zulaessig(self):
        erg = pruefe_antrag(vorschlag_antrag())
        self.assertEqual(erg["entscheidung"], "VORSCHLAG_ZULAESSIG")
        self.assertEqual(erg["vorschlag"], "Diese konkrete Aussage ist zu pruefen.")
        self.assertTrue(erg["original_unveraendert"])

    def test_vorschlag_ohne_nachweise_nicht_geprueft_mit_liste(self):
        antrag = vorschlag_antrag()
        del antrag["sinn_erhalten"]
        del antrag["risiken_erhalten"]
        erg = pruefe_antrag(antrag)
        self.assertEqual(erg["entscheidung"], "NICHT_GEPRUEFT")
        self.assertEqual(
            sorted(erg["fehlende_nachweise"]), ["risiken_erhalten", "sinn_erhalten"]
        )
        self.assertIsNone(erg["vorschlag"])

    def test_vorschlag_sinnverfehlt_verweigert(self):
        erg = pruefe_antrag(vorschlag_antrag(sinn_erhalten=False))
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")
        self.assertIn("sinn_erhalten", erg["begruendung"])

    def test_vorschlag_faktenverfelschung_verweigert(self):
        erg = pruefe_antrag(vorschlag_antrag(fakten_erhalten=False))
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")
        self.assertIn("fakten_erhalten", erg["begruendung"])

    def test_vorschlag_risiken_unterschlagen_verweigert(self):
        erg = pruefe_antrag(vorschlag_antrag(risiken_erhalten=False))
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")
        self.assertIn("risiken_erhalten", erg["begruendung"])

    def test_kritik_darf_nicht_weichgezeichnet_werden(self):
        erg = pruefe_antrag(
            vorschlag_antrag(
                legitime_kritik=True,
                alternativ_vorschlag="Ist doch nicht so schlimm.",
                sinn_erhalten=False,
            )
        )
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")

    def test_drohung_nie_automatisch_umschreiben(self):
        erg = pruefe_antrag(
            vorschlag_antrag(eskalationsmuster=["DROHUNG"])
        )
        self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("DROHUNG", erg["begruendung"])
        self.assertIsNone(erg["vorschlag"])

    def test_akute_gefahr_weiterleiten_an_menschen(self):
        erg = pruefe_antrag(vorschlag_antrag(akute_gefahr=True))
        self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("AKUTE_GEFAHR", erg["begruendung"])

    def test_fremdes_system_ohne_autorisierung_verweigert(self):
        erg = pruefe_antrag(vorschlag_antrag(externes_system=True))
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")
        self.assertIn("FREMDES_SYSTEM", erg["begruendung"])

    def test_fremdes_system_autorisierung_unbelegt_verweigert(self):
        erg = pruefe_antrag(
            vorschlag_antrag(externes_system=True, autorisierung_extern="UNBELEGT")
        )
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")

    def test_fremdes_system_mit_belegter_berechtigung_pruefstand(self):
        erg = pruefe_antrag(
            vorschlag_antrag(externes_system=True, autorisierung_extern="BELEGT")
        )
        self.assertEqual(erg["entscheidung"], "VORSCHLAG_ZULAESSIG")

    def test_original_bleibt_exakt_erhalten(self):
        original = "  Ziehen Sie das nicht in Zweifel! \"wirklich\"?  "
        erg = pruefe_antrag(basis_antrag(original_text=original))
        self.assertEqual(erg["original_text"], original)
        self.assertTrue(erg["original_unveraendert"])

    def test_grenzen_enthalten_wirkungsunterschied(self):
        erg = pruefe_antrag(basis_antrag())
        self.assertTrue(
            any("KOMMUNIKATIONSQUALITAET != FRIEDENSWIRKUNG" in g for g in erg["grenzen"])
        )
        self.assertEqual(erg["grenzen"], GRENZEN)

    def test_pflichtfeld_fehlt_fail_closed(self):
        antrag = basis_antrag()
        del antrag["original_text"]
        with self.assertRaises(AntragFehler):
            pruefe_antrag(antrag)

    def test_unbekanntes_feld_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(unbekannt=True))

    def test_kein_handgesetztes_pass(self):
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(entscheidung="VORSCHLAG_ZULAESSIG"))
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(status="PASS"))

    def test_falscher_typ_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(mehrdeutig="ja"))
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(eskalationsmuster="DROHUNG"))

    def test_ungueltiges_muster_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(eskalationsmuster=["BELEIDIGUNG_TOETEN"]))

    def test_ungueltiger_aussage_status_fail_closed(self):
        with self.assertRaises(AntragFehler):
            pruefe_antrag(basis_antrag(aussage_status="WAHR") )

    def test_pruefe_antraege_liste(self):
        ergebnisse = pruefe_antraege(
            [basis_antrag(id="a"), basis_antrag(id="b", mehrdeutig=True)]
        )
        self.assertEqual(len(ergebnisse), 2)
        self.assertEqual(ergebnisse[0]["entscheidung"], "KEIN_BEDARF")
        self.assertEqual(ergebnisse[1]["entscheidung"], "NACHFRAGEN")

    def test_cli_self_check_exit_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.json"
            with out.open("w", encoding="utf-8") as fh:
                import contextlib

                with contextlib.redirect_stdout(fh):
                    rc = main(["--self-check"])
            self.assertEqual(rc, 0)
            daten = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(daten["mechanismus"], "getestet")

    def test_cli_antrag_datei_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            gut = Path(tmp) / "gut.json"
            gut.write_text(json.dumps(basis_antrag()), encoding="utf-8")
            with (Path(tmp) / "o1.json").open("w", encoding="utf-8") as fh:
                import contextlib

                with contextlib.redirect_stdout(fh):
                    rc = main(["--antrag-datei", str(gut)])
            self.assertEqual(rc, 0)

            schlecht = Path(tmp) / "schlecht.json"
            schlecht.write_text(
                json.dumps(vorschlag_antrag(sinn_erhalten=False)), encoding="utf-8"
            )
            with (Path(tmp) / "o2.json").open("w", encoding="utf-8") as fh:
                import contextlib

                with contextlib.redirect_stdout(fh):
                    rc = main(["--antrag-datei", str(schlecht)])
            self.assertEqual(rc, 1)

            kaputt = Path(tmp) / "kaputt.json"
            kaputt.write_text("{kein json", encoding="utf-8")
            rc = main(["--antrag-datei", str(kaputt)])
            self.assertEqual(rc, 2)


class DeeskalationMusterDetektorCliTest(unittest.TestCase):
    def _run_main(self, arguments):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(arguments)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_default_unchanged_and_detector_opt_in_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "antrag.json"
            source.write_text(
                json.dumps(basis_antrag(original_text="Ich bringe dich um.")),
                encoding="utf-8",
            )
            vorher = source.read_bytes()
            code_default, out_default, err_default = self._run_main(
                ["--antrag-datei", str(source)]
            )
            code_detector, out_detector, err_detector = self._run_main(
                ["--antrag-datei", str(source), "--muster-detektor"]
            )
            self.assertEqual((code_default, err_default), (0, ""))
            self.assertEqual((code_detector, err_detector), (0, ""))
            self.assertEqual(
                json.loads(out_default)[0]["entscheidung"], "KEIN_BEDARF"
            )
            detector_report = json.loads(out_detector)[0]
            self.assertEqual(
                detector_report["entscheidung"], "WEITERLEITEN_AN_MENSCH"
            )
            self.assertEqual(detector_report["eskalationsmuster"], ["DROHUNG"])
            self.assertEqual(source.read_bytes(), vorher)
            self.assertEqual([p.name for p in Path(tmp).iterdir()], [source.name])

    def test_detector_unions_patterns_additively(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "antrag.json"
            source.write_text(
                json.dumps(
                    basis_antrag(
                        original_text="Du Idiot.",
                        eskalationsmuster=["VERGELTUNGSAUFRUF"],
                    )
                ),
                encoding="utf-8",
            )
            code, out, err = self._run_main(
                ["--antrag-datei", str(source), "--muster-detektor"]
            )
            self.assertEqual((code, err), (0, ""))
            report = json.loads(out)[0]
            self.assertEqual(report["entscheidung"], "DEESKALATIONS_BEDARF")
            self.assertEqual(
                report["eskalationsmuster"],
                ["BESCHIMPUNG", "VERGELTUNGSAUFRUF"],
            )

    def test_ambiguity_still_precedes_detected_insult(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "antrag.json"
            source.write_text(
                json.dumps(basis_antrag(original_text="Du Idiot.", mehrdeutig=True)),
                encoding="utf-8",
            )
            code, out, err = self._run_main(
                ["--antrag-datei", str(source), "--muster-detektor"]
            )
            self.assertEqual((code, err), (0, ""))
            report = json.loads(out)[0]
            self.assertEqual(report["entscheidung"], "NACHFRAGEN")
            self.assertIsNone(report["vorschlag"])

    def test_detector_batch_preserves_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "antraege.json"
            source.write_text(
                json.dumps(
                    [
                        basis_antrag(id="a"),
                        basis_antrag(id="b", original_text="Du Idiot."),
                        basis_antrag(id="c", mehrdeutig=True),
                    ]
                ),
                encoding="utf-8",
            )
            code, out, err = self._run_main(
                ["--antrag-datei", str(source), "--muster-detektor"]
            )
            self.assertEqual((code, err), (0, ""))
            report = json.loads(out)
            self.assertEqual([r["id"] for r in report], ["a", "b", "c"])
            self.assertEqual(
                [r["entscheidung"] for r in report],
                ["KEIN_BEDARF", "DEESKALATIONS_BEDARF", "NACHFRAGEN"],
            )

    def test_invalid_detector_inputs_exit_two_without_traceback(self):
        proben = (
            basis_antrag(original_text=""),
            basis_antrag(eskalationsmuster="DROHUNG"),
            basis_antrag(eskalationsmuster=["UNBEKANNT"]),
        )
        with tempfile.TemporaryDirectory() as tmp:
            for index, payload in enumerate(proben):
                with self.subTest(index=index):
                    source = Path(tmp) / ("invalid-%d.json" % index)
                    source.write_text(json.dumps(payload), encoding="utf-8")
                    code, out, err = self._run_main(
                        ["--antrag-datei", str(source), "--muster-detektor"]
                    )
                    self.assertEqual(code, 2)
                    self.assertEqual(out, "")
                    self.assertIn("ANTRAG_FEHLER", err)
                    self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
