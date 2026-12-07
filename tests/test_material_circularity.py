"""
Tests fuer controller/material_circularity (MAX-BEST
MATERIAL_CIRCULARITY_V1). Die Ehrlichkeitsregeln sind verriegelt:
UNKNOWN propagiert (niemals 0, niemals geraten), Domainverletzungen
sind fail-closed Fehler (KEIN stilles Clampen), INPUT-Rezyklatanteil
und OUTPUT-Recyclingquote bleiben getrennt (Input != Output),
Substitution ist ein Design-GATE vor den sieben Stufen
(Stufe != Regel). Alle Zahlen hier sind HANDRECHNUNGEN bzw. Fixtures,
kein V91-Messwert (ANNAHME != MESSUNG).
"""
from __future__ import annotations

import json
import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller import material_circularity as mc


class DomainTest(unittest.TestCase):
    def test_stufen_sieben_und_reihenfolge(self):
        self.assertEqual(len(mc.STUFEN), 7)
        self.assertEqual(mc.STUFEN[0], "VERMEIDEN")
        self.assertEqual(mc.STUFEN[-1], "RESTSTOFFE_VERWERTEN_ENTSORGEN")
        self.assertNotIn("SUBSTITUTION", mc.STUFEN)

    def test_substitution_ist_design_gate_nicht_stufe(self):
        # Mit Nachweis: Anteil wird gemessen.
        r = mc.design_gate_substitution(0.5, True)
        self.assertEqual(r["wert"], 50.0)
        # Ohne Gleichwertigkeits-Nachweis: NICHT_GEPRUEFT (NACHWEIS != BEHAUPTUNG).
        r2 = mc.design_gate_substitution(0.5, "behauptet")
        self.assertIsNone(r2["wert"])
        self.assertEqual(r2["status"], "NICHT_GEPRUEFT")

    def test_domain_fail_closed(self):
        with self.assertRaises(mc.MaterialInputError):
            mc.rezyklatanteil_input(-1.0, 10.0)
        with self.assertRaises(mc.MaterialInputError):
            mc.netto_lebensdauerleistung(10, 10.0, 1.5)  # eta_rt > 1
        with self.assertRaises(mc.MaterialInputError):
            mc.lieferketten_konzentration([0.5, 1.2])  # Anteil > 1
        with self.assertRaises(mc.MaterialInputError):
            mc.netto_lebensdauerleistung(10, 10.0, 0.9, soh_ende=1.2)
        with self.assertRaises(mc.MaterialInputError):
            mc.bewerte_materialkreislauf("kein-dict")


class QuotenTest(unittest.TestCase):
    def test_rezyklatanteil_input_handrechnung(self):
        # 30 kg Rezyklat in 120 kg neuem Material = 25 %.
        r = mc.rezyklatanteil_input(30.0, 120.0)
        self.assertEqual(r["status"], "VALID")
        self.assertAlmostEqual(r["wert"], 25.0)

    def test_recyclingquote_output_getrennt_von_input(self):
        # 60 kg netto zurueckgewonnen von 100 kg Altgeraet = 60 %.
        r = mc.recyclingquote_output(60.0, 100.0)
        self.assertAlmostEqual(r["wert"], 60.0)
        # GLEICHE Zahlen, ANDERE Kennzahl: Input- und Output-Seite sind
        # getrennte Messgroessen (Input != Output), hier mit
        # unterschiedlichen Werten verriegelt:
        r_in = mc.rezyklatanteil_input(30.0, 120.0)   # 25 %
        self.assertNotEqual(r_in["wert"], r["wert"])

    def test_quote_nenner_null_ist_nicht_geprueft(self):
        r = mc.wiederverwendungsquote(5.0, 0.0)
        self.assertIsNone(r["wert"])
        self.assertEqual(r["status"], "NICHT_GEPRUEFT")

    def test_quote_zaehler_groesser_nenner_fail_closed(self):
        with self.assertRaises(mc.MaterialInputError):
            mc.recyclingquote_output(120.0, 100.0)

    def test_quote_unknown_propagiert(self):
        r = mc.wiederverwendungsquote(None, 100.0)
        self.assertIsNone(r["wert"])
        self.assertEqual(r["status"], "NICHT_GEPRUEFT")


class LebensdauerleistungTest(unittest.TestCase):
    def test_netto_lebensdauerleistung_handrechnung(self):
        # 3000 Vollzyklen * 10 kWh * 0.9 * mittel(1.0,0.8)=0.9 -> 24300 kWh.
        r = mc.netto_lebensdauerleistung(3000, 10.0, 0.9, 1.0, 0.8)
        self.assertEqual(r["status"], "VALID")
        self.assertAlmostEqual(r["wert"], 24300.0)

    def test_ohne_degradationsdaten_gleich_soh(self):
        # soh_ende nicht angegeben: keine Degradation behauptet.
        r = mc.netto_lebensdauerleistung(100, 5.0, 0.8)
        self.assertAlmostEqual(r["wert"], 400.0)

    def test_null_zyklen_sind_null_nicht_unknown(self):
        r = mc.netto_lebensdauerleistung(0, 10.0, 0.9)
        self.assertEqual(r["wert"], 0.0)
        self.assertEqual(r["status"], "VALID")

    def test_nennleistung_kein_ersatz(self):
        # Ohne Zyklenangabe: NICHT_GEPRUEFT, NICHT Nennleistung als
        # Lebensdauerleistung ausgegeben (NENN != LEBENSDAUER).
        r = mc.netto_lebensdauerleistung(None, 10.0, 0.9)
        self.assertIsNone(r["wert"])

    def test_primaerintensitaet_mit_lebensdauerleistung(self):
        # 100 kg / 24300 kWh = 0.0041152263 kg/kWh.
        e = mc.netto_lebensdauerleistung(3000, 10.0, 0.9, 1.0, 0.8)["wert"]
        r = mc.primaerrohstoff_intensitaet(100.0, e)
        self.assertAlmostEqual(r["wert"], 100.0 / 24300.0, places=9)
        r2 = mc.primaerrohstoff_intensitaet(100.0, None)
        self.assertIsNone(r2["wert"])


class WeiterMetrikenTest(unittest.TestCase):
    def test_reparaturfaehigkeit(self):
        r = mc.reparaturfaehigkeit(30, False)
        self.assertEqual(r["wert"], 30)
        self.assertFalse(r["sonderwerkzeug"])
        self.assertIsNone(mc.reparaturfaehigkeit(30, None)["wert"])

    def test_aufbereitungsaufwand_handrechnung(self):
        r = mc.aufbereitungsaufwand(200.0, 120.0, 600.0)
        self.assertAlmostEqual(r["kwh_pro_kg"]["wert"], 200.0 / 120.0)
        self.assertAlmostEqual(r["wasser_l_pro_kg"]["wert"], 5.0)

    def test_lieferketten_konzentration(self):
        r = mc.lieferketten_konzentration([0.4, 0.3, 0.3])
        self.assertAlmostEqual(r["wert"], 40.0)
        self.assertIsNone(mc.lieferketten_konzentration([])["wert"])
        self.assertIsNone(mc.lieferketten_konzentration([0.4, None])["wert"])


class BewertungsUndVergleichTest(unittest.TestCase):
    FIXTUR = {
        "m_primaer_kg": 100.0, "m_neu_kg": 120.0, "m_rezyklat_kg": 30.0,
        "m_gesamt_kg": 120.0, "m_reuse_kg": 24.0,
        "m_rueckgewonnen_kg": 60.0, "m_altgeraet_kg": 100.0,
        "vollzyklen": 3000, "kapazitaet_kwh": 10.0, "eta_rt": 0.9,
        "soh_start": 1.0, "soh_ende": 0.8,
        "ersetzungsanteil": 0.5, "gleichwertig_nachweis": True,
        "austauschzeit_min": 30, "sonderwerkzeug_flag": False,
        "e_prozess_kwh": 200.0, "m_kg": 120.0,
        "laenderanteile": [0.4, 0.3, 0.3],
    }

    def test_bewerte_lieferant_aggregat(self):
        r = mc.bewerte_materialkreislauf(self.FIXTUR)
        self.assertAlmostEqual(r["rezyklatanteil_input"]["wert"], 25.0)
        self.assertAlmostEqual(r["recyclingquote_output"]["wert"], 60.0)
        self.assertAlmostEqual(r["wiederverwendungsquote"]["wert"], 20.0)
        self.assertAlmostEqual(r["design_gate_substitution"]["wert"], 50.0)
        self.assertAlmostEqual(
            r["primaerrohstoff_intensitaet"]["wert"],
            100.0 / 24300.0, places=9)

    def test_leerer_datensatz_ist_komplett_unknown(self):
        r = mc.bewerte_materialkreislauf({})
        einfach = [m for m in r.values() if isinstance(m, dict) and "wert" in m]
        self.assertEqual(len(einfach), 7)
        for m in einfach:
            self.assertIsNone(m["wert"])
            self.assertEqual(m["status"], "NICHT_GEPRUEFT")
        # zusammengesetzte Metriken ebenso UNKNOWN:
        self.assertEqual(r["aufbereitungsaufwand"]["kwh_pro_kg"]["status"],
                         "NICHT_GEPRUEFT")
        self.assertEqual(r["lieferketten_konzentration"]["status"],
                         "NICHT_GEPRUEFT")

    def test_vergleich_delta_und_unknown_propagation(self):
        b = dict(self.FIXTUR)
        b["m_rezyklat_kg"] = 60.0  # 50 % Input-Rezyklat
        v = mc.vergleiche_varianten(self.FIXTUR, b)
        self.assertAlmostEqual(v["delta"]["rezyklatanteil_input"]["delta"], 25.0)
        # Eine Seite UNKNOWN => Delta UNKNOWN (kein 0-Ersatz):
        v2 = mc.vergleiche_varianten({}, self.FIXTUR)
        self.assertIsNone(v2["delta"]["rezyklatanteil_input"]["delta"])


class CliTest(unittest.TestCase):
    def test_self_check_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            ergebnis_pfad = pathlib.Path(tmp) / "out.json"
            import subprocess
            code = subprocess.call(
                [sys.executable, "-m", "controller.material_circularity",
                 "--self-check"],
                stdout=open(ergebnis_pfad, "w"))
            self.assertEqual(code, 0)
            ergebnis = json.loads(ergebnis_pfad.read_text(encoding="utf-8"))
        self.assertEqual(ergebnis["mechanismus"], "getestet")
        self.assertEqual(ergebnis["reale_stuecklisten"], "NICHT_GEPRUEFT")

    def test_eingabe_cli_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            eingabe = pathlib.Path(tmp) / "in.json"
            ergebnis_pfad = pathlib.Path(tmp) / "out.json"
            eingabe.write_text(json.dumps(self.FIXTUR if hasattr(self, "FIXTUR")
                                           else BewertungsUndVergleichTest.FIXTUR),
                               encoding="utf-8")
            import subprocess
            code = subprocess.call(
                [sys.executable, "-m", "controller.material_circularity",
                 "--eingabe", str(eingabe)],
                stdout=open(ergebnis_pfad, "w"))
            self.assertEqual(code, 0)
            ergebnis = json.loads(ergebnis_pfad.read_text(encoding="utf-8"))
        self.assertAlmostEqual(ergebnis["rezyklatanteil_input"]["wert"], 25.0)

    def test_ohne_argumente_exit_2(self):
        import subprocess
        code = subprocess.call(
            [sys.executable, "-m", "controller.material_circularity"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
