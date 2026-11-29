"""Tests fuer controller/hard_off_controller.py (HARD_OFF-Schaltentscheidungskern).

Kernprinzipien: UNKNOWN != PASS (nicht verifizierbare Eingabe => GESPERRT,
keine stille Schaetzung), ENTSCHEIDUNG != VOLLZUG (das Modul schaltet nichts,
jede reale Ausfuehrung bleibt allowlist-pflichtig je Aktion),
ANNAHME != MESSUNG (idle/wakeup/expected_off sind Prognose-Parameter),
Min-60-Korrektur des Betreiber-Durchlaufs ist festgenagelt:
bei 40 Min Auszeit und 620 W Ueberschuss gilt ON, nicht HARD_OFF.
"""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from controller.hard_off_controller import (  # noqa: E402
    AKTION_GESPERRT,
    AKTION_KEINE,
    AKTION_SCHALT_AN,
    AKTION_SCHALT_AUS,
    HardOffConfigError,
    REFERENZ_SZENARIO,
    Regelkreis,
    SystemConfig,
    ZUSTAND_HARD_OFF,
    ZUSTAND_ON,
    laufe_szenario,
)


class SystemConfigTest(unittest.TestCase):
    def test_defaults_sind_die_betreiber_regeln(self):
        cfg = SystemConfig()
        self.assertEqual(cfg.on_threshold_w, 500.0)
        self.assertEqual(cfg.off_threshold_w, 200.0)
        self.assertEqual(cfg.min_on_minutes, 15)
        self.assertEqual(cfg.min_off_minutes, 30)
        self.assertEqual(cfg.idle_power_w, 40.0)
        self.assertEqual(cfg.wakeup_cost_wh, 5.0)

    def test_totband_muss_positiv_sein(self):
        with self.assertRaises(HardOffConfigError):
            SystemConfig(on_threshold_w=200.0, off_threshold_w=200.0)
        with self.assertRaises(HardOffConfigError):
            SystemConfig(on_threshold_w=150.0, off_threshold_w=200.0)

    def test_unendliche_und_negative_werte_fail_closed(self):
        for kwargs in (
            {"on_threshold_w": math.inf},
            {"off_threshold_w": math.nan},
            {"min_on_minutes": -1},
            {"min_off_minutes": 0},
            {"idle_power_w": -0.1},
            {"wakeup_cost_wh": math.nan},
            {"expected_off_minutes": 0.0},
            {"on_threshold_w": True},
        ):
            with self.assertRaises(HardOffConfigError):
                SystemConfig(**kwargs)


class ReferenzszenarioTest(unittest.TestCase):
    """Der Betreiber-Durchlauf 29.11.2026 inklusive Min-60-Korrektur."""

    def test_acht_referenzpunkte_exakt(self):
        ergebnisse = laufe_szenario(REFERENZ_SZENARIO)
        erwartet = [
            (0, ZUSTAND_ON, AKTION_KEINE),
            (10, ZUSTAND_ON, AKTION_KEINE),
            (20, ZUSTAND_HARD_OFF, AKTION_SCHALT_AUS),
            (30, ZUSTAND_HARD_OFF, AKTION_KEINE),
            (45, ZUSTAND_HARD_OFF, AKTION_KEINE),
            (60, ZUSTAND_ON, AKTION_SCHALT_AN),
            (70, ZUSTAND_ON, AKTION_GESPERRT),
            # Kernlast bei Min 80: Last ist seit Min 60 schon ON
            # (korrigierter Weckfall), Kernlast-Schutz haelt => KEINE neue
            # Schaltung. Im manuellen Lauf war die Last da noch HARD_OFF.
            (80, ZUSTAND_ON, AKTION_KEINE),
        ]
        self.assertEqual(len(ergebnisse), len(erwartet))
        for res, (minute, zustand, aktion) in zip(ergebnisse, erwartet):
            self.assertEqual(res["minute"], minute)
            self.assertEqual(res["zustand"], zustand)
            self.assertEqual(res["aktion"], aktion)

    def test_min60_ist_der_weckfall_kein_block(self):
        """Fehler im manuellen Lauf: 40 Min Auszeit >= 30 Min => ON."""
        ergebnisse = laufe_szenario(REFERENZ_SZENARIO)
        self.assertEqual(ergebnisse[5]["minute"], 60)
        self.assertEqual(ergebnisse[5]["zustand"], ZUSTAND_ON)
        self.assertEqual(ergebnisse[5]["aktion"], AKTION_SCHALT_AN)

    def test_min45_blockiert_weil_auszeit_noch_laeuft(self):
        ergebnisse = laufe_szenario(REFERENZ_SZENARIO)
        self.assertEqual(ergebnisse[4]["zustand"], ZUSTAND_HARD_OFF)
        self.assertIn("Mindest-OFF-Zeit laeuft (25/30 Min)",
                      ergebnisse[4]["grund"])

    def test_selbstpruefung_exit_0(self):
        from controller.hard_off_controller import main
        self.assertEqual(main(["--self-check"]), 0)


class HystereseTest(unittest.TestCase):
    def test_totband_on_450w_bleibt_on(self):
        k = Regelkreis()
        res = k.bewerte(20, 450.0, True, True, False)
        self.assertEqual(res["zustand"], ZUSTAND_ON)
        self.assertEqual(res["aktion"], AKTION_KEINE)

    def test_totband_hard_off_400w_bleibt_hard_off(self):
        k = Regelkreis()
        k.bewerte(20, 180.0, True, True, False)
        res = k.bewerte(30, 400.0, True, True, False)
        self.assertEqual(res["zustand"], ZUSTAND_HARD_OFF)
        self.assertEqual(res["aktion"], AKTION_KEINE)

    def test_kein_flattern_am_bandrand(self):
        k = Regelkreis()
        # 200 W exakt: NICHT unter der AUS-Schwelle => ON bleibt.
        res = k.bewerte(20, 200.0, True, True, False)
        self.assertEqual(res["zustand"], ZUSTAND_ON)
        # 500 W exakt: AN-Schwelle erreicht => Weckfall, wenn Auszeit reicht.
        k3 = Regelkreis()
        k3.zustand = ZUSTAND_HARD_OFF
        k3.letzter_wechsel_min = 0
        res3 = k3.bewerte(30, 500.0, True, True, False)
        self.assertEqual(res3["zustand"], ZUSTAND_ON)
        self.assertEqual(res3["aktion"], AKTION_SCHALT_AN)


class MindestzeitenTest(unittest.TestCase):
    def test_min_on_blockiert_abschaltung(self):
        k = Regelkreis()
        res = k.bewerte(10, 100.0, True, True, False)
        self.assertEqual(res["zustand"], ZUSTAND_ON)
        self.assertEqual(res["aktion"], AKTION_KEINE)
        self.assertIn("Mindest-ON-Zeit laeuft (10/15 Min)", res["grund"])

    def test_min_off_blockiert_aufweckung(self):
        k = Regelkreis()
        k.bewerte(20, 180.0, True, True, False)
        res = k.bewerte(45, 620.0, True, True, False)
        self.assertEqual(res["zustand"], ZUSTAND_HARD_OFF)
        self.assertEqual(res["aktion"], AKTION_KEINE)


class VerifikationsGatesTest(unittest.TestCase):
    def test_zaehler_unverifiziert_blockiert_ohne_zustandswechsel(self):
        k = Regelkreis()
        res = k.bewerte(70, 800.0, False, True, False)
        self.assertEqual(res["aktion"], AKTION_GESPERRT)
        self.assertEqual(res["zustand"], ZUSTAND_ON)
        self.assertIn("Zaehler nicht verifiziert", res["grund"])

    def test_zaehler_unverifiziert_blockiert_auch_im_hard_off(self):
        k = Regelkreis()
        k.bewerte(20, 180.0, True, True, False)
        res = k.bewerte(70, 800.0, False, True, False)
        self.assertEqual(res["aktion"], AKTION_GESPERRT)
        self.assertEqual(res["zustand"], ZUSTAND_HARD_OFF)

    def test_kein_weckpfad_kein_hard_off(self):
        k = Regelkreis()
        res = k.bewerte(20, 180.0, True, False, False)
        self.assertEqual(res["aktion"], AKTION_GESPERRT)
        self.assertEqual(res["zustand"], ZUSTAND_ON)
        self.assertIn("Kein Hardware-Weckpfad", res["grund"])

    def test_nicht_bool_gates_fail_closed(self):
        k = Regelkreis()
        for meter in (None, 1, "yes", 0.0):
            res = k.bewerte(10, 650.0, meter, True, False)
            self.assertEqual(res["aktion"], AKTION_GESPERRT, f"meter={meter!r}")

    def test_surplus_nicht_endlich_fail_closed(self):
        k = Regelkreis()
        for wert in (None, math.nan, math.inf, -math.inf, "650", True, [650]):
            res = k.bewerte(10, wert, True, True, False)
            self.assertEqual(res["aktion"], AKTION_GESPERRT, f"surplus={wert!r}")
            self.assertIn("UNKNOWN = Stopp", res["grund"])

    def test_zeitregression_fail_closed(self):
        k = Regelkreis()
        k.bewerte(20, 180.0, True, True, False)
        res = k.bewerte(15, 650.0, True, True, False)
        self.assertEqual(res["aktion"], AKTION_GESPERRT)
        self.assertIn("Zeitregression", res["grund"])

    def test_minute_muss_int_sein(self):
        k = Regelkreis()
        res = k.bewerte(10.5, 650.0, True, True, False)
        self.assertEqual(res["aktion"], AKTION_GESPERRT)


class KernlastTest(unittest.TestCase):
    def test_kernlast_schlaegt_zaehler_gate(self):
        """Grundversorgung geht IMMER an, auch ohne verifizierten Zaehler."""
        k = Regelkreis()
        k.bewerte(20, 180.0, True, True, False)
        self.assertEqual(k.zustand, ZUSTAND_HARD_OFF)
        res = k.bewerte(80, 100.0, False, False, True)
        self.assertEqual(res["zustand"], ZUSTAND_ON)
        self.assertEqual(res["aktion"], AKTION_SCHALT_AN)
        self.assertIn("Kernlast-Schutz", res["grund"])

    def test_kernlast_bleibt_on_ohne_zaehler_aktion(self):
        k = Regelkreis()
        res = k.bewerte(5, 700.0, False, True, True)
        self.assertEqual(res["zustand"], ZUSTAND_ON)
        self.assertEqual(res["aktion"], AKTION_KEINE)


class NettoBilanzTest(unittest.TestCase):
    def test_prognose_kleiner_aufweckkosten_bleibt_on(self):
        cfg = SystemConfig(idle_power_w=40.0, wakeup_cost_wh=50.0,
                           expected_off_minutes=60.0)
        k = Regelkreis(config=cfg)
        res = k.bewerte(20, 180.0, True, True, False)
        self.assertEqual(res["zustand"], ZUSTAND_ON)
        self.assertEqual(res["aktion"], AKTION_KEINE)
        self.assertIn("Keine Netto-Einsparung", res["grund"])

    def test_prognose_groesser_aufweckkosten_schaltet_aus(self):
        cfg = SystemConfig(idle_power_w=40.0, wakeup_cost_wh=5.0,
                           expected_off_minutes=60.0)
        k = Regelkreis(config=cfg)
        res = k.bewerte(20, 180.0, True, True, False)
        self.assertEqual(res["zustand"], ZUSTAND_HARD_OFF)
        self.assertEqual(res["aktion"], AKTION_SCHALT_AUS)

    def test_betreibergebot_steht_im_grund(self):
        k = Regelkreis(config=SystemConfig(wakeup_cost_wh=999.0))
        res = k.bewerte(20, 180.0, True, True, False)
        self.assertIn("bleibt ON", res["grund"])


class DeterminismusUndFormTest(unittest.TestCase):
    def test_gleiche_eingaben_gleiche_ausgaben(self):
        erste = laufe_szenario(REFERENZ_SZENARIO)
        zweite = laufe_szenario(REFERENZ_SZENARIO)
        self.assertEqual(erste, zweite)

    def test_ergebnisfelder_vollstaendig(self):
        k = Regelkreis()
        res = k.bewerte(10, 450.0, True, True, False)
        for feld in ("minute", "zustand", "aktion", "grund",
                     "surplus_w", "vergangen_min"):
            self.assertIn(feld, res)

    def test_negativer_ueberschuss_ist_endlich_und_gueltig(self):
        """Defizit ist physikalisch echt: unter AUS-Schwelle => HARD_OFF."""
        k = Regelkreis()
        res = k.bewerte(20, -50.0, True, True, False)
        self.assertEqual(res["aktion"], AKTION_SCHALT_AUS)


class QuelltextDisziplinTest(unittest.TestCase):
    """ASCII-pure (ausser der Pflicht-AXIOM-Zeile) und ohne I/O im Kern."""

    def test_ascii_pure_ausser_axiom_zeile(self):
        pfad = Path(__file__).resolve().parents[1] / "controller" / "hard_off_controller.py"
        zeilen = pfad.read_text(encoding="utf-8").splitlines()
        nicht_ascii = [z for z in zeilen
                       if any(ord(c) > 127 for c in z)
                       and "Schöpfung" not in z]
        self.assertEqual(nicht_ascii, [])
        self.assertTrue(any("Schöpfung" in z for z in zeilen[:15]))

    def test_kein_netz_kein_datei_io_im_kern(self):
        pfad = Path(__file__).resolve().parents[1] / "controller" / "hard_off_controller.py"
        quelle = pfad.read_text(encoding="utf-8")
        for verbot in ("import socket", "import urllib", "import requests",
                       "import subprocess", "open(", "os.remove",
                       "pathlib.Path(", "shutil"):
            self.assertNotIn(verbot, quelle, f"verbotener I/O-Baustein: {verbot}")


if __name__ == "__main__":
    unittest.main()
