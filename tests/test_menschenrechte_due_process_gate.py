"""Tests fuer controller/menschenrechte_due_process_gate.py (Issue #276 F7)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller import menschenrechte_due_process_gate as gate


VOLLER_ANTRAG = {
    "id": "t-1",
    "entscheidungsart": "scoring_beispiel",
    "konsequential": True,
    "betroffene_rechtsgueter": ["PRIVATSPHAERE", "RECHTSBEHELF"],
    "personenbezogene_daten": True,
    "datenschutz_folgenabschaetzung": "BELEGT",
    "menschliche_pruefung": "BELEGT",
    "unabhaengige_pruefung": "BELEGT",
    "rechtsbehelf_einspruch": "BELEGT",
    "reversibel": True,
    "evidenz_status": "BELEGT",
}


def antrag(**overrides):
    basis = dict(VOLLER_ANTRAG)
    basis.update(overrides)
    return basis


class ValidierungTest(unittest.TestCase):
    def test_gueltiger_antrag_wird_angenommen(self):
        self.assertIs(gate._validiere_antrag(antrag(), 0)["id"], "t-1")

    def test_kein_objekt_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(["kein", "dict"], 0)

    def test_pflichtfeld_fehlt_fail_closed(self):
        a = antrag()
        del a["menschliche_pruefung"]
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(a, 0)

    def test_leere_id_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(antrag(id="   "), 0)

    def test_unbekanntes_feld_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(antrag(boese="feld"), 0)

    def test_booleans_muessen_echt_sein(self):
        for feld in ("konsequential", "personenbezogene_daten", "reversibel"):
            with self.assertRaises(gate.AntragFehler, msg=feld):
                gate._validiere_antrag(antrag(**{feld: "ja"}), 0)

    def test_status_ausserhalb_kanon_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(antrag(evidenz_status="PASS"), 0)

    def test_rechtsgueter_ausserhalb_kanon_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(antrag(betroffene_rechtsgueter=["FREIHEIT_ALLEM"]), 0)

    def test_rechtsgueter_leer_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(antrag(betroffene_rechtsgueter=[]), 0)

    def test_rechtsgueter_duplikat_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(
                antrag(betroffene_rechtsgueter=["KRITIK", "KRITIK"]), 0
            )

    def test_menschenwuerde_feld_typ_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate._validiere_antrag(antrag(menschenwuerde_gefaehrdet="ja"), 0)


class BewertungTest(unittest.TestCase):
    def test_voll_belegt_bestanden(self):
        e = gate.bewerte_antrag(gate._validiere_antrag(antrag(), 0))
        self.assertEqual(e["entscheidung"], "BESTANDEN_MIT_MENSCHLICHER_PRUEFUNG")
        self.assertEqual(e["fehlende_nachweise"], [])

    def test_menschenwuerde_gefaehrdet_verweigert(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(antrag(menschenwuerde_gefaehrdet=True), 0)
        )
        self.assertEqual(e["entscheidung"], "VERWEIGERT")

    def test_konsequential_ohne_menschliche_pruefung_weiterleiten(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(antrag(menschliche_pruefung="UNBELEGT"), 0)
        )
        self.assertEqual(e["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("menschliche_pruefung", e["fehlende_nachweise"])

    def test_konsequential_ohne_unabhaengige_pruefung_weiterleiten(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(antrag(unabhaengige_pruefung="UNBELEGT"), 0)
        )
        self.assertEqual(e["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("unabhaengige_pruefung", e["fehlende_nachweise"])

    def test_konsequential_ohne_rechtsbehelf_weiterleiten(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(antrag(rechtsbehelf_einspruch="UNBELEGT"), 0)
        )
        self.assertEqual(e["entscheidung"], "WEITERLEITEN_AN_MENSCH")

    def test_konsequential_nicht_reversibel_weiterleiten(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(antrag(reversibel=False), 0)
        )
        self.assertEqual(e["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("reversibel", e["fehlende_nachweise"])

    def test_nicht_geprueft_mit_liste(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(antrag(evidenz_status="NICHT_GEPRUEFT"), 0)
        )
        self.assertEqual(e["entscheidung"], "NICHT_GEPRUEFT")
        self.assertEqual(e["fehlende_nachweise"], ["evidenz_status"])

    def test_personenbezogen_ohne_dsfa_weiterleiten(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(
                antrag(datenschutz_folgenabschaetzung="UNBELEGT"), 0
            )
        )
        self.assertEqual(e["entscheidung"], "WEITERLEITEN_AN_MENSCH")
        self.assertIn("datenschutz_folgenabschaetzung", e["fehlende_nachweise"])

    def test_nicht_personenbezogen_dsfa_nicht_erforderlich(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(
                antrag(personenbezogene_daten=False,
                      datenschutz_folgenabschaetzung="NICHT_GEPRUEFT"),
                0,
            )
        )
        self.assertEqual(e["entscheidung"], "BESTANDEN_MIT_MENSCHLICHER_PRUEFUNG")

    def test_nicht_konsequential_ohne_dsfa_bestanden(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(
                antrag(konsequential=False, personenbezogene_daten=False,
                      datenschutz_folgenabschaetzung="UNBELEGT"),
                0,
            )
        )
        self.assertEqual(e["entscheidung"], "BESTANDEN_MIT_MENSCHLICHER_PRUEFUNG")

    def test_verweigert_hat_keine_fehlenden_nachweise(self):
        e = gate.bewerte_antrag(
            gate._validiere_antrag(antrag(menschenwuerde_gefaehrdet=True), 0)
        )
        self.assertEqual(e["fehlende_nachweise"], [])

    def test_alle_entscheidungen_im_kanon(self):
        for a in (
            antrag(),
            antrag(menschenwuerde_gefaehrdet=True),
            antrag(menschliche_pruefung="UNBELEGT"),
            antrag(evidenz_status="NICHT_GEPRUEFT"),
        ):
            e = gate.bewerte_antrag(gate._validiere_antrag(a, 0))
            self.assertIn(e["entscheidung"], gate.ENTSCHEIDUNGEN)


class AggregatUndCliTest(unittest.TestCase):
    def test_bewerte_antraege_aggregiert(self):
        bericht = gate.bewerte_antraege([antrag(), antrag(id="t-2", evidenz_status="NICHT_GEPRUEFT")])
        self.assertEqual(bericht["schema"], gate.SCHEMA)
        self.assertEqual(bericht["anzahl"], 2)
        self.assertEqual(bericht["ergebnisse"][1]["entscheidung"], "NICHT_GEPRUEFT")

    def test_leere_liste_fail_closed(self):
        with self.assertRaises(gate.AntragFehler):
            gate.bewerte_antraege([])

    def test_self_check_pass(self):
        erg = gate.self_check()
        self.assertEqual(erg["self_check"], "PASS")
        self.assertEqual(erg["echte_messung"], "NICHT_GEPRUEFT")

    def test_cli_antraege_datei_und_exitcodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            ok = Path(tmp) / "ok.json"
            ok.write_text(json.dumps([antrag()]), encoding="utf-8")
            self.assertEqual(gate.main(["--antraege", str(ok)]), 0)
            ng = Path(tmp) / "ng.json"
            ng.write_text(
                json.dumps([antrag(evidenz_status="NICHT_GEPRUEFT")]),
                encoding="utf-8",
            )
            self.assertEqual(gate.main(["--antraege", str(ng)]), 1)
            bad = Path(tmp) / "bad.json"
            bad.write_text("{kein json", encoding="utf-8")
            self.assertEqual(gate.main(["--antraege", str(bad)]), 2)

    def test_cli_self_check_exit_0(self):
        self.assertEqual(gate.main(["--self-check"]), 0)


class KonventionTest(unittest.TestCase):
    def test_agathon_header_pflichtzeilen_vorhanden(self):
        quell = (Path(__file__).resolve().parents[1]
                 / "controller" / "menschenrechte_due_process_gate.py")
        kopf = "\n".join(quell.read_text(encoding="utf-8").splitlines()[:15])
        for zeile in (
            "V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)",
            "STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)",
            "AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.",
        ):
            self.assertIn(zeile, kopf)

    def test_schema_gepinnt(self):
        self.assertEqual(gate.SCHEMA, "v91.menschenrechte_due_process_gate.v1")

    def test_doku_gepinnt(self):
        dok = (Path(__file__).resolve().parents[1] / "docs"
               / "V91-MENSCHENRECHTE-DUE-PROCESS-GATE-2026-12-25.md")
        text = dok.read_text(encoding="utf-8")
        for phrase in (
            "GATE != ENTSCHEIDUNG",
            "UNKNOWN != PASS",
            "allowlist-pflichtig",
            "Issue #276",
        ):
            self.assertIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
