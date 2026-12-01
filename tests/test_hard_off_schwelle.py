"""
Tests: controller/hard_off_schwelle.py (HARD_OFF-Dynamische Schwelle,
Betreiber-Direktive 01.12.2026: Autonomie INNERHALB fester Grenzen).

Pinnen: Ruheposition 500/200 W bleibt unveraendert ohne Messreihe,
Grenzen oder bei zu wenigen Werten (UNKNOWN != BEWEGUNG); Totband
bleibt exakt 300 W; Bewegung nur innerhalb der Betreiber-Grenzen;
Determinismus (keine Zeit, kein Zufall); fail-closed auf ungueltige
Eingaben; REUSE SystemConfig/Regelkreis aus hard_off_controller
(KEIN zweiter Regelkreis, NO_DUPLICATE_SYSTEMS).
"""
import unittest

from controller.hard_off_controller import Regelkreis, SystemConfig
from controller.hard_off_schwelle import (
    DEFAULT_MIN_OFF_MINUTES,
    DEFAULT_MIN_ON_MINUTES,
    DEFAULT_OFF_W,
    DEFAULT_ON_W,
    HardOffSchwelleError,
    MIN_WERTE,
    STATUS_FESTGELEGT,
    STATUS_NICHT_GEPRUEFT,
    TOTBAND_W,
    SchwellenGrenzen,
    lege_schwelle_fest,
    main as schwelle_main,
)

GRENZEN = SchwellenGrenzen(300.0, 600.0)


class DynamischeSchwelleTests(unittest.TestCase):

    def test_betriebsregeln_gepinnt(self):
        self.assertEqual(500.0, DEFAULT_ON_W)
        self.assertEqual(200.0, DEFAULT_OFF_W)
        self.assertEqual(300.0, TOTBAND_W)
        self.assertEqual(15, DEFAULT_MIN_ON_MINUTES)
        self.assertEqual(30, DEFAULT_MIN_OFF_MINUTES)
        self.assertEqual(12, MIN_WERTE)

    def test_ohne_grenzen_keine_bewegung(self):
        ergebnis = lege_schwelle_fest([400.0] * MIN_WERTE, None)
        self.assertEqual(STATUS_NICHT_GEPRUEFT, ergebnis["status"])
        self.assertEqual(500.0, ergebnis["config"].on_threshold_w)
        self.assertEqual(200.0, ergebnis["config"].off_threshold_w)
        self.assertEqual("grenzen_fehlen", ergebnis["nachweis"]["quelle"])

    def test_ohne_messreihe_keine_bewegung(self):
        ergebnis = lege_schwelle_fest(None, GRENZEN)
        self.assertEqual(STATUS_NICHT_GEPRUEFT, ergebnis["status"])
        self.assertEqual(500.0, ergebnis["config"].on_threshold_w)
        self.assertEqual("messreihe_fehlt", ergebnis["nachweis"]["quelle"])

    def test_zu_wenige_werte_keine_bewegung(self):
        ergebnis = lege_schwelle_fest([400.0] * (MIN_WERTE - 1), GRENZEN)
        self.assertEqual(STATUS_NICHT_GEPRUEFT, ergebnis["status"])
        self.assertEqual(MIN_WERTE - 1, ergebnis["nachweis"]["n"])
        self.assertEqual("zu_wenige_werte", ergebnis["nachweis"]["quelle"])

    def test_festlegung_median_innerhalb_grenzen(self):
        ergebnis = lege_schwelle_fest([400.0] * MIN_WERTE, GRENZEN)
        self.assertEqual(STATUS_FESTGELEGT, ergebnis["status"])
        self.assertEqual(550.0, ergebnis["config"].on_threshold_w)
        self.assertEqual(250.0, ergebnis["config"].off_threshold_w)

    def test_klemmung_an_untergrenze(self):
        ergebnis = lege_schwelle_fest([50.0] * MIN_WERTE, GRENZEN)
        self.assertEqual(STATUS_FESTGELEGT, ergebnis["status"])
        self.assertEqual(450.0, ergebnis["config"].on_threshold_w)  # 300 + 150
        self.assertEqual(150.0, ergebnis["config"].off_threshold_w)

    def test_klemmung_an_obergrenze(self):
        ergebnis = lege_schwelle_fest([900.0] * MIN_WERTE, GRENZEN)
        self.assertEqual(750.0, ergebnis["config"].on_threshold_w)  # 600 + 150
        self.assertEqual(450.0, ergebnis["config"].off_threshold_w)

    def test_totband_bleibt_exakt(self):
        for reihe in ([400.0] * MIN_WERTE, [900.0] * MIN_WERTE,
                      [50.0] * MIN_WERTE, list(range(100, 700))):
            ergebnis = lege_schwelle_fest(reihe, GRENZEN)
            if ergebnis["status"] == STATUS_FESTGELEGT:
                self.assertEqual(
                    TOTBAND_W,
                    ergebnis["config"].on_threshold_w
                    - ergebnis["config"].off_threshold_w)

    def test_determinismus(self):
        erste = lege_schwelle_fest([300.0, 500.0] * (MIN_WERTE // 2), GRENZEN)
        zweite = lege_schwelle_fest([300.0, 500.0] * (MIN_WERTE // 2), GRENZEN)
        self.assertEqual(erste["nachweis"], zweite["nachweis"])
        self.assertEqual(erste["config"], zweite["config"])

    def test_reversibel_ruheposition(self):
        bewegt = lege_schwelle_fest([900.0] * MIN_WERTE, GRENZEN)
        self.assertEqual(STATUS_FESTGELEGT, bewegt["status"])
        zurueck = lege_schwelle_fest([900.0] * MIN_WERTE, None)
        self.assertEqual(STATUS_NICHT_GEPRUEFT, zurueck["status"])
        self.assertEqual(DEFAULT_ON_W, zurueck["config"].on_threshold_w)
        self.assertEqual(DEFAULT_OFF_W, zurueck["config"].off_threshold_w)

    def test_min_zeiten_bleiben_erhalten(self):
        basis = SystemConfig(min_on_minutes=20, min_off_minutes=45)
        ergebnis = lege_schwelle_fest([400.0] * MIN_WERTE, GRENZEN, basis=basis)
        self.assertEqual(20, ergebnis["config"].min_on_minutes)
        self.assertEqual(45, ergebnis["config"].min_off_minutes)

    def test_fail_closed_ungueltige_grenzen(self):
        with self.assertRaises(HardOffSchwelleError):
            SchwellenGrenzen(600.0, 300.0)  # min >= max
        with self.assertRaises(HardOffSchwelleError):
            SchwellenGrenzen(100.0, 600.0)  # off wuerde negativ
        with self.assertRaises(HardOffSchwelleError):
            SchwellenGrenzen("300", 600.0)  # keine Zahl
        with self.assertRaises(HardOffSchwelleError):
            SchwellenGrenzen(float("nan"), 600.0)

    def test_fail_closed_ungueltige_messwerte(self):
        for reihe in ([400.0, -1.0], [400.0, "x"], [400.0, None],
                      [400.0, True], [400.0, float("inf")], "keine Liste"):
            with self.assertRaises(HardOffSchwelleError):
                lege_schwelle_fest(reihe, GRENZEN)

    def test_nachweis_vollstaendig(self):
        ergebnis = lege_schwelle_fest([400.0] * MIN_WERTE, GRENZEN)
        nachweis = ergebnis["nachweis"]
        for feld in ("alte_on_w", "alte_off_w", "totband_w", "min_werte",
                     "n", "median_w", "mitte_w", "neue_on_w", "neue_off_w",
                     "mitte_min_w", "mitte_max_w", "quelle"):
            self.assertIn(feld, nachweis)
        self.assertEqual(500.0, nachweis["alte_on_w"])
        self.assertEqual(550.0, nachweis["neue_on_w"])
        self.assertEqual("messreihe_median", nachweis["quelle"])

    def test_regelkreis_akzeptiert_dynamische_config(self):
        ergebnis = lege_schwelle_fest([400.0] * MIN_WERTE, GRENZEN)
        kreis = Regelkreis(config=ergebnis["config"])
        # AN 550 / AUS 250: Surplus 300 haelt ON (>= 250), 100 schaltet Richtung OFF
        status_on = kreis.bewerte(0, 300.0, True, True, False)
        self.assertEqual("ON", status_on["zustand"])
        self.assertEqual("KEINE", status_on["aktion"])
        kreis2 = Regelkreis(config=ergebnis["config"])
        status_off = kreis2.bewerte(20, 100.0, True, True, False)
        self.assertEqual("HARD_OFF", status_off["zustand"])
        self.assertEqual("SCHALT_AUS", status_off["aktion"])

    def test_self_check_exit_0(self):
        self.assertEqual(0, schwelle_main(["--self-check"]))


if __name__ == "__main__":
    unittest.main()
