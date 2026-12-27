"""Tests fuer controller/voluntary_federation_gate.py (Issue #276 F8)."""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller import voluntary_federation_gate as gate


def voll_antrag(**overrides):
    base = {
        "id": "t-1",
        "antragsteller_node": "node-a",
        "ziel_node": "node-b",
        "ressource_bereich": ["DATENFLUESSE", "PROTOKOLLE"],
        "opt_in_nachweis": "BELEGT",
        "autorisierung": "BELEGT",
        "lokale_kontrolle_bleibt": True,
        "participation_freiwillig": True,
        "reversibel": True,
        "evidenz_status": "BELEGT",
    }
    base.update(overrides)
    return base


class SelfCheckTest(unittest.TestCase):
    def test_self_check_pass(self):
        erg = gate.self_check()
        self.assertEqual(erg["self_check"], "PASS")
        self.assertEqual(erg["schema"], gate.SCHEMA)
        self.assertEqual(erg["echte_messung"], "NICHT_GEPRUEFT")


class EntscheidungTest(unittest.TestCase):
    def test_bestanden(self):
        erg = gate.bewerte_antrag(gate._validiere_antrag(voll_antrag(), 0))
        self.assertEqual(erg["entscheidung"], "BESTANDEN")
        self.assertEqual(erg["fehlende_nachweise"], [])

    def test_verweigert_bei_fremder_autoritaet(self):
        erg = gate.bewerte_antrag(
            gate._validiere_antrag(voll_antrag(fremde_autoritaet=True), 0)
        )
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")

    def test_verweigert_hat_vorrang_vor_nicht_geprueft(self):
        erg = gate.bewerte_antrag(gate._validiere_antrag(
            voll_antrag(fremde_autoritaet=True, evidenz_status="NICHT_GEPRUEFT"), 0))
        self.assertEqual(erg["entscheidung"], "VERWEIGERT")

    def test_nicht_geprueft_propagiert(self):
        for feld in ("opt_in_nachweis", "autorisierung", "evidenz_status"):
            erg = gate.bewerte_antrag(gate._validiere_antrag(
                voll_antrag(**{feld: "NICHT_GEPRUEFT"}), 0))
            self.assertEqual(erg["entscheidung"], "NICHT_GEPRUEFT")
            self.assertEqual(erg["fehlende_nachweise"], [feld])

    def test_weiterleiten_bei_unbelegt(self):
        for feld in ("opt_in_nachweis", "autorisierung", "evidenz_status"):
            erg = gate.bewerte_antrag(gate._validiere_antrag(
                voll_antrag(**{feld: "UNBELEGT"}), 0))
            self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
            self.assertIn(feld, erg["fehlende_nachweise"])

    def test_weiterleiten_bei_verlorener_lokaler_kontrolle(self):
        erg = gate.bewerte_antrag(gate._validiere_antrag(
            voll_antrag(lokale_kontrolle_bleibt=False), 0))
        self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("lokale_kontrolle_bleibt", erg["fehlende_nachweise"])

    def test_weiterleiten_bei_unfreiwillig(self):
        erg = gate.bewerte_antrag(gate._validiere_antrag(
            voll_antrag(participation_freiwillig=False), 0))
        self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("participation_freiwillig", erg["fehlende_nachweise"])

    def test_weiterleiten_bei_nicht_reversibel(self):
        erg = gate.bewerte_antrag(gate._validiere_antrag(
            voll_antrag(reversibel=False), 0))
        self.assertEqual(erg["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("reversibel", erg["fehlende_nachweise"])

    def test_selbst_node_moeglich_aber_gleiche_regeln(self):
        erg = gate.bewerte_antrag(gate._validiere_antrag(
            voll_antrag(antragsteller_node="node-a", ziel_node="node-a"), 0))
        self.assertEqual(erg["entscheidung"], "BESTANDEN")

    def test_schluessel_bereich_erlaubt_aber_gleiche_regeln(self):
        erg = gate.bewerte_antrag(gate._validiere_antrag(
            voll_antrag(ressource_bereich=["SCHLUESSEL"]), 0))
        self.assertEqual(erg["entscheidung"], "BESTANDEN")
        erg2 = gate.bewerte_antrag(gate._validiere_antrag(
            voll_antrag(ressource_bereich=["SCHLUESSEL"], autorisierung="UNBELEGT"), 0))
        self.assertEqual(erg2["entscheidung"], "WEITERLEITEN_AN_MENSCH")


class ValidierungTest(unittest.TestCase):
    def test_kein_objekt(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(["kein", "dict"], 0)

    def test_pflichtfelder_fehlen(self):
        with self.assertRaises(gate.AntragFehler) as cm:
            gate._validiere_antrag({"id": "x"}, 0)
        self.assertIn("PFLICHTFELDER_FEHLEN", str(cm.exception))

    def test_unbekanntes_feld(self):
        with self.assertRaises(gate.AntragFehler) as cm:
            gate._validiere_antrag(voll_antrag(geheimnis="x"), 0)
        self.assertIn("UNBEKANNTES_FELD", str(cm.exception))

    def test_id_leer(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(voll_antrag(id="   "), 0)

    def test_node_felder_leer(self):
        for feld in ("antragsteller_node", "ziel_node"):
            with self.assertRaises(gate.AntragFehler):
                gate._validiere_antrag(voll_antrag(**{feld: ""}), 0)

    def test_booleans_pflicht(self):
        for feld in ("lokale_kontrolle_bleibt", "participation_freiwillig", "reversibel"):
            with self.assertRaises(gate.AntragFehler):
                gate._validiere_antrag(voll_antrag(**{feld: "ja"}), 0)

    def test_fremde_autoritaet_muss_bool_sein(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(voll_antrag(fremde_autoritaet="ja"), 0)

    def test_statusfeld_unbekannt(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(voll_antrag(opt_in_nachweis="VIELLEICHT"), 0)

    def test_bereich_unzulaessig(self):
        for bad in ([], ["HAUSHALT"], ["DATENFLUESSE", "DATENFLUESSE"], "DATENFLUESSE", [1]):
            with self.assertRaises(gate.AntragFehler):
                gate._validiere_antrag(voll_antrag(ressource_bereich=bad), 0)

    def test_alle_erlaubten_bereiche(self):
        bereiche = sorted(gate.RESSOURCEN_BEREICHE)
        erg = gate.bewerte_antrag(gate._validiere_antrag(
            voll_antrag(ressource_bereich=bereiche), 0))
        self.assertEqual(erg["entscheidung"], "BESTANDEN")


class BatchTest(unittest.TestCase):
    def test_leere_liste_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate.bewerte_antraege([])

    def test_keine_liste_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate.bewerte_antraege({"id": "x"})

    def test_batch_schema_und_anzahl(self):
        erg = gate.bewerte_antraege([
            voll_antrag(id="b-1"),
            voll_antrag(id="b-2", evidenz_status="NICHT_GEPRUEFT"),
        ])
        self.assertEqual(erg["schema"], gate.SCHEMA)
        self.assertEqual(erg["anzahl"], 2)
        self.assertEqual(erg["ergebnisse"][0]["entscheidung"], "BESTANDEN")
        self.assertEqual(erg["ergebnisse"][1]["entscheidung"], "NICHT_GEPRUEFT")

    def test_batch_ein_fehler_wirft(self):
        with self.assertRaises(gate.AntragFehler):
            gate.bewerte_antraege([voll_antrag(id="ok"), {"id": "kaputt"}])


class CliTest(unittest.TestCase):
    def test_self_check_exit_0(self):
        self.assertEqual(gate.main(["--self-check"]), 0)

    def test_antraege_datei_exit_0(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "antraege.json"
            p.write_text(json.dumps([voll_antrag()]), encoding="utf-8")
            self.assertEqual(gate.main(["--antraege", str(p)]), 0)

    def test_antraege_mit_nicht_geprueft_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "antraege.json"
            p.write_text(json.dumps([voll_antrag(autorisierung="NICHT_GEPRUEFT")]),
                         encoding="utf-8")
            self.assertEqual(gate.main(["--antraege", str(p)]), 1)

    def test_ungueltige_datei_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "antraege.json"
            p.write_text("{kein json", encoding="utf-8")
            self.assertEqual(gate.main(["--antraege", str(p)]), 2)

    def test_fehlende_datei_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "gibt_es_nicht.json"
            self.assertEqual(gate.main(["--antraege", str(p)]), 2)

    def test_ohne_args_exit_2(self):
        with self.assertRaises(SystemExit) as cm:
            gate.main([])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
