"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Tests: pruefbare Modulvertraege Energie/Digital/Kreislauf (Issue #526).
Pins: REUSE uas_record 113 + evidence_report, UNKNOWN != PASS,
KEINE_IMPUTATION, RECOVERY_FIRST, Formgueltigkeit != Messung.
"""
import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller import modul_vertrag as mv  # noqa: E402
from controller.modul_vertrag import (  # noqa: E402
    ModulVertragError,
    berechne_eta,
    build_modul_vertrag,
    pruefe_vertrag,
)


def _mw(name, wert, evidenz=None):
    basis = {
        "messgroesse": name,
        "wert": wert,
        "einheit": "kWh",
        "quelle": "Betreiber-Angabe",
        "kalibrierstatus": "NICHT GEPRUEFT",
        "unsicherheit": "UNKNOWN",
    }
    if evidenz:
        basis["evidenz"] = evidenz
    return basis


def _energie_vertrag(evidenz=None, messwerte=None, **kwargs):
    return build_modul_vertrag(
        domain="ENERGIE",
        action_id="test-energie-001",
        hypothesis="Energiemodul: Wirkungsgrad formal beschreiben.",
        pr_ref="none",
        vibe_mark="none",
        commit_sha="none",
        messwerte=messwerte
        or [
            _mw("e_nutz_kwh", 2.0, evidenz),
            _mw("e_gesamt_kwh", 10.0, evidenz),
        ],
        **kwargs,
    )


class TestEta(unittest.TestCase):
    def test_eta_einfach(self):
        self.assertAlmostEqual(berechne_eta(2.0, 10.0), 0.2)

    def test_eta_unknown_bleibt_unknown(self):
        self.assertEqual(berechne_eta("UNKNOWN", 10.0), "UNKNOWN")
        self.assertEqual(berechne_eta(2.0, "UNKNOWN"), "UNKNOWN")

    def test_eta_nenner_null_fail_closed(self):
        with self.assertRaises(ModulVertragError):
            berechne_eta(2.0, 0.0)

    def test_eta_groesser_1_verweigert(self):
        with self.assertRaises(ModulVertragError):
            berechne_eta(11.0, 10.0)


class TestBau(unittest.TestCase):
    def test_gueltiger_vertrag_und_rueckpruefung(self):
        vertrag = _energie_vertrag()
        status, fehler = pruefe_vertrag(vertrag)
        self.assertEqual(status, "VERTRAG_GUELTIG_FORMAL")
        self.assertEqual(fehler, [])
        self.assertEqual(vertrag["uas_record"]["schema_version"], "113.0.0")
        self.assertEqual(vertrag["uas_record"]["cycle_stage"], "INPUT")

    def test_domain_ausserhalb_drei_verweigert(self):
        with self.assertRaises(ModulVertragError):
            build_modul_vertrag(
                domain="RUESTUNG",
                action_id="x",
                hypothesis="x",
                pr_ref="x",
                vibe_mark="x",
                commit_sha="x",
                messwerte=[_mw("a", 1.0)],
            )

    def test_negativer_wert_fail_closed(self):
        with self.assertRaises(ModulVertragError):
            _energie_vertrag(messwerte=[_mw("e_nutz_kwh", -1.0)])

    def test_unbekanntes_messwertfeld_fail_closed(self):
        mw = _mw("e_nutz_kwh", 1.0)
        mw["erfundenes_feld"] = "x"
        with self.assertRaises(ModulVertragError):
            _energie_vertrag(messwerte=[mw])

    def test_pflichtfeld_fehlt_fail_closed(self):
        mw = _mw("e_nutz_kwh", 1.0)
        del mw["quelle"]
        with self.assertRaises(ModulVertragError):
            _energie_vertrag(messwerte=[mw])

    def test_unknown_wird_nicht_durch_null_ersetzt(self):
        vertrag = _energie_vertrag(messwerte=[_mw("e_nutz_kwh", "UNKNOWN"), _mw("e_gesamt_kwh", 10.0)])
        self.assertEqual(vertrag["uas_record"]["unknowns"][-1].strip()[:13], "Vertragswerte")

    def test_evidenz_macht_belegt_ohne_evidenz_nicht(self):
        ohne = _energie_vertrag()
        mit = _energie_vertrag(evidenz=["ledger::seq-0042"])
        ohne_status = {i["claim"][:16]: i["status"] for i in ohne["evidence_report"]["items"]}
        mit_status = {i["claim"][:16]: i["status"] for i in mit["evidence_report"]["items"]}
        self.assertTrue(all(s == "NICHT GEPRÜFT" for s in ohne_status.values()))
        self.assertTrue(all(s == "BELEGT" for k, s in mit_status.items() if "eta" not in k))
        eta = [i for i in mit["evidence_report"]["items"] if i["claim"].startswith("ENERGIE: eta")][0]
        self.assertEqual(eta["status"], "NICHT GEPRÜFT")

    def test_eta_item_nur_bei_energie(self):
        vertrag = build_modul_vertrag(
            domain="KREISLAUF",
            action_id="k1",
            hypothesis="k",
            pr_ref="x",
            vibe_mark="x",
            commit_sha="x",
            messwerte=[_mw("ruecklaufquote_anteil", 0.5)],
        )
        self.assertFalse(any("eta" in i["claim"] for i in vertrag["evidence_report"]["items"]))

    def test_hohes_risiko_ohne_rollback_verweigert(self):
        with self.assertRaises(ModulVertragError):
            _energie_vertrag(risk_level="HIGH")

    def test_hohes_risiko_mit_rollback_ok(self):
        vertrag = _energie_vertrag(
            risk_level="HIGH",
            rollback={"available": True, "procedure": "Vertrag verwerfen, Daten unveraendert lassen."},
        )
        self.assertEqual(vertrag["uas_record"]["risk_level"], "HIGH")

    def test_unknown_kein_pass(self):
        vertrag = _energie_vertrag()
        # Manipulation: unbekanntes Feld muss auffallen (UNKNOWN != PASS).
        vertrag["uas_record"]["erfunden"] = 1
        status, _ = pruefe_vertrag(vertrag)
        self.assertEqual(status, "UNGUELTIG")

    def test_honesty_unknowns_enthalten(self):
        vertrag = _energie_vertrag()
        self.assertTrue(
            any("#101/#103" in u for u in vertrag["uas_record"]["unknowns"])
        )


class TestCLI(unittest.TestCase):
    def test_self_check_exit_0(self):
        self.assertEqual(mv._cli(["--self-check"]), 0)

    def test_validate_datei(self):
        vertrag = _energie_vertrag()
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "vertrag.json"
            p.write_text(json.dumps(vertrag), encoding="utf-8")
            self.assertEqual(mv._cli(["--validate", str(p)]), 0)
            p.write_text("{}", encoding="utf-8")
            self.assertEqual(mv._cli(["--validate", str(p)]), 2)
            p.write_text("kein json", encoding="utf-8")
            self.assertEqual(mv._cli(["--validate", str(p)]), 1)

    def test_created_at_wird_uebernommen(self):
        vertrag = _energie_vertrag(created_at="2026-12-19T07:30:00+00:00")
        self.assertEqual(
            vertrag["uas_record"]["origin"]["timestamp_utc"],
            "2026-12-19T07:30:00+00:00",
        )


if __name__ == "__main__":
    unittest.main()
