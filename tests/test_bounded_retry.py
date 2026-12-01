#!/usr/bin/env python3
"""Tests fuer controller/bounded_retry.py (Issue #8-Rest, SYNTHETIC_TEST_DATA).

Regeln: stdlib-only, KEIN echtes Schlafen (Schlafe-Stub injiziert),
KEINE Dateien ausserhalb von tempfile/eigener Erzeugung (Dauerregel
aus PR #525: Runner-Umgebung ist nicht die Sandbox).
"""
from __future__ import annotations

import math
import pathlib
import subprocess
import sys
import unittest

REPO_WURZEL = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_WURZEL / "controller"))

import bounded_retry  # noqa: E402


def _stub() -> "list[float]":
    """Injizierter Schlaf-Ersatz: zaehlt nur, wartet nie."""
    aufrufe: "list[float]" = []
    return aufrufe


def _fail_n_then_value(n: int, wert=7):
    """Aufrufzaehler: schlaegt n-mal fehl, liefert dann wert."""
    zustand = {"zaehler": 0}

    def fn():
        zustand["zaehler"] += 1
        if zustand["zaehler"] <= n:
            raise RuntimeError("TransientError-%d" % zustand["zaehler"])
        return wert

    return fn


class GrenzPruefungen(unittest.TestCase):
    def test_versuche_null_und_negativ_fail_closed(self):
        for ungueltig in (0, -1, 2.5, True, "3", None):
            with self.assertRaises(bounded_retry.BoundedRetryError):
                bounded_retry.begrenzte_wiederholung(
                    fn=lambda: 1, versuche=ungueltig, schlafe=lambda s: None
                )

    def test_grundverzoegerung_ungueltig_fail_closed(self):
        for ungueltig in (0, -1, math.nan, math.inf, "1", None):
            with self.assertRaises(bounded_retry.BoundedRetryError):
                bounded_retry.begrenzte_wiederholung(
                    fn=lambda: 1, versuche=1, grundverzoegerung_s=ungueltig,
                    schlafe=lambda s: None,
                )

    def test_maximalverzoegerung_unter_grund_fail_closed(self):
        with self.assertRaises(bounded_retry.BoundedRetryError):
            bounded_retry.begrenzte_wiederholung(
                fn=lambda: 1, versuche=1, grundverzoegerung_s=2.0,
                maximalverzoegerung_s=1.0, schlafe=lambda s: None,
            )

    def test_budget_ungueltig_fail_closed(self):
        for ungueltig in (0, -2.0, math.nan, math.inf):
            with self.assertRaises(bounded_retry.BoundedRetryError):
                bounded_retry.begrenzte_wiederholung(
                    fn=lambda: 1, versuche=2, gesamtverzoegerung_s=ungueltig,
                    schlafe=lambda s: None,
                )


class BackoffFormel(unittest.TestCase):
    def test_exponentiell_bis_cap(self):
        ergebnis = [
            bounded_retry.naechste_verzoegerung_s(1.0, 4.0, n)
            for n in (1, 2, 3, 4, 5)
        ]
        self.assertEqual(ergebnis, [1.0, 2.0, 4.0, 4.0, 4.0])

    def test_fehler_nummer_ungueltig_fail_closed(self):
        for ungueltig in (0, -1, 1.5, True, None):
            with self.assertRaises(bounded_retry.BoundedRetryError):
                bounded_retry.naechste_verzoegerung_s(1.0, 4.0, ungueltig)


class Wiederholung(unittest.TestCase):
    def test_erfolg_im_ersten_versuch_ohne_warten(self):
        aufrufe = _stub()
        ergebnis = bounded_retry.begrenzte_wiederholung(
            fn=lambda: "ok", versuche=3, schlafe=aufrufe.append
        )
        self.assertEqual(ergebnis["status"], "ERFOLG")
        self.assertEqual(ergebnis["wert"], "ok")
        self.assertEqual(ergebnis["versuche_ausgefuehrt"], 1)
        self.assertEqual(ergebnis["fehlversuche"], 0)
        self.assertEqual(aufrufe, [])

    def test_erfolg_im_dritten_versuch_mit_backoff(self):
        aufrufe = _stub()
        ergebnis = bounded_retry.begrenzte_wiederholung(
            fn=_fail_n_then_value(2), versuche=3,
            grundverzoegerung_s=1.0, maximalverzoegerung_s=30.0,
            schlafe=aufrufe.append,
        )
        self.assertEqual(ergebnis["status"], "ERFOLG")
        self.assertEqual(ergebnis["fehlversuche"], 2)
        self.assertEqual(aufrufe, [1.0, 2.0])

    def test_aufgegeben_ohne_totes_warten(self):
        aufrufe = _stub()
        ergebnis = bounded_retry.begrenzte_wiederholung(
            fn=_fail_n_then_value(10**6), versuche=4,
            grundverzoegerung_s=1.0, maximalverzoegerung_s=8.0,
            schlafe=aufrufe.append,
        )
        self.assertEqual(ergebnis["status"], "AUFGEGEBEN")
        self.assertEqual(ergebnis["wert"], None)
        self.assertIn("TransientError-4", ergebnis["letzter_fehler"])
        self.assertEqual(ergebnis["versuche_ausgefuehrt"], 4)
        # KEIN_TOTES_WARTEN: (versuche - 1) Schlafe, nie mehr.
        self.assertEqual(aufrufe, [1.0, 2.0, 4.0])
        self.assertEqual(ergebnis["verlauf"][-1], "AUFGEGEBEN")

    def test_budget_erschoepft_beendet_vor_versuch(self):
        aufrufe = _stub()
        ergebnis = bounded_retry.begrenzte_wiederholung(
            fn=_fail_n_then_value(10**6), versuche=5,
            grundverzoegerung_s=1.0, maximalverzoegerung_s=30.0,
            gesamtverzoegerung_s=3.5, schlafe=aufrufe.append,
        )
        # Warteplan: 1 + 2 = 3 ok; naechste 4 > Restbudget -> Abbruch.
        self.assertEqual(ergebnis["status"], "AUFGEGEBEN")
        self.assertEqual(aufrufe, [1.0, 2.0])
        self.assertEqual(ergebnis["versuche_ausgefuehrt"], 3)
        self.assertIn("BUDGET_ERSCHOEPFT", ergebnis["verlauf"])
        self.assertEqual(ergebnis["verlauf"][-1], "AUFGEGEBEN")

    def test_budget_genau_ausgenutzt_erlaubt_versuch(self):
        aufrufe = _stub()
        ergebnis = bounded_retry.begrenzte_wiederholung(
            fn=_fail_n_then_value(2, wert="dritter"), versuche=3,
            grundverzoegerung_s=1.0, maximalverzoegerung_s=30.0,
            gesamtverzoegerung_s=3.0, schlafe=aufrufe.append,
        )
        self.assertEqual(ergebnis["status"], "ERFOLG")
        self.assertEqual(ergebnis["wert"], "dritter")
        self.assertEqual(aufrufe, [1.0, 2.0])

    def test_letzter_fehler_wird_nicht_geschluckt(self):
        aufrufe = _stub()
        ergebnis = bounded_retry.begrenzte_wiederholung(
            fn=_fail_n_then_value(10**6), versuche=1, schlafe=aufrufe.append
        )
        self.assertEqual(ergebnis["status"], "AUFGEGEBEN")
        self.assertIn("TransientError-1", ergebnis["letzter_fehler"])
        self.assertEqual(ergebnis["verzoegerungen_s"], [])

    def test_determinismus_gleiche_eingabe_gleiches_ergebnis(self):
        aufrufe_a = _stub()
        aufrufe_b = _stub()
        ergebnis_a = bounded_retry.begrenzte_wiederholung(
            fn=_fail_n_then_value(10**6), versuche=3,
            grundverzoegerung_s=1.0, maximalverzoegerung_s=30.0,
            schlafe=aufrufe_a.append,
        )
        ergebnis_b = bounded_retry.begrenzte_wiederholung(
            fn=_fail_n_then_value(10**6), versuche=3,
            grundverzoegerung_s=1.0, maximalverzoegerung_s=30.0,
            schlafe=aufrufe_b.append,
        )
        self.assertEqual(ergebnis_a, ergebnis_b)
        self.assertEqual(aufrufe_a, aufrufe_b)

    def test_keyboard_interrupt_wird_durchgereicht(self):
        def abbruch():
            raise KeyboardInterrupt("Abbruch")

        with self.assertRaises(KeyboardInterrupt):
            bounded_retry.begrenzte_wiederholung(
                fn=abbruch, versuche=3, schlafe=_stub().append
            )

    def test_schema_angabe_und_grenzen_im_ergebnis(self):
        ergebnis = bounded_retry.begrenzte_wiederholung(
            fn=lambda: 1, versuche=2, schlafe=_stub().append
        )
        self.assertEqual(ergebnis["schema"], "v91.bounded_retry.v1")
        self.assertEqual(ergebnis["grenzen"]["versuche"], 2)


class Selbstcheck(unittest.TestCase):
    def test_self_check_exit_0(self):
        prozess = subprocess.run(
            [sys.executable, str(REPO_WURZEL / "controller" / "bounded_retry.py"),
             "--self-check"],
            capture_output=True, text=True,
        )
        self.assertEqual(prozess.returncode, 0, prozess.stderr)

    def test_ohne_argument_exit_2(self):
        prozess = subprocess.run(
            [sys.executable, str(REPO_WURZEL / "controller" / "bounded_retry.py")],
            capture_output=True, text=True,
        )
        self.assertEqual(prozess.returncode, 2)


if __name__ == "__main__":
    unittest.main()
