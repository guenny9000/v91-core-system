#!/usr/bin/env python3
"""Tests fuer controller/workload_nenner.py (Issue #419 Workload-Nenner).

ASCII-pure. Nur echte Berechnungen, KEINE Datenfiktion, keine Dateien
ausserhalb tempfile/eigener Erzeugung (hier: ueberhaupt keine Dateien).
"""
import datetime
import unittest

from controller.workload_nenner import (
    ALLOWED_UNITS,
    FORMAT_VERSION,
    NICHT_GEPRUEFT,
    NORMALIZED,
    REVIEW_STATUS,
    WorkloadNennerError,
    evaluate,
    normalize_saving,
    pruefe_fenster,
)

S0 = "2026-11-30T06:00:00+00:00"
S1 = "2026-11-30T07:00:00+00:00"
W0 = "2026-11-30T05:00:00+00:00"
W1 = "2026-11-30T08:00:00+00:00"


def _saving(value):
    return {"saving_start": S0, "saving_end": S1, "saving_value": value}


def _workload(value, einheit="produktion"):
    return {"workload_start": W0, "workload_end": W1,
            "workload_value": value, "einheit": einheit}


class NormalizeTest(unittest.TestCase):
    def test_echte_division(self):
        r = normalize_saving(10.0, 4.0, "produktion")
        self.assertEqual(r["status"], NORMALIZED)
        self.assertAlmostEqual(r["normalized_value"], 2.5)

    def test_drei_einheiten_erlaubt(self):
        for einheit in ALLOWED_UNITS:
            self.assertEqual(normalize_saving(6.0, 2.0, einheit)["status"], NORMALIZED)

    def test_null_nenner_niemals_null_ersatz(self):
        r = normalize_saving(10.0, 0.0, "produktion")
        self.assertEqual(r["status"], NICHT_GEPRUEFT)
        self.assertNotIn("normalized_value", r)

    def test_negativer_nenner_fail_closed(self):
        self.assertEqual(normalize_saving(10.0, -2.0, "belegung")["status"], NICHT_GEPRUEFT)

    def test_falsche_einheit_fail_closed(self):
        r = normalize_saving(1.0, 2.0, "fremd_einheit")
        self.assertEqual(r["status"], NICHT_GEPRUEFT)
        self.assertIn("erlaubt", r)

    def test_bool_wird_abgelehnt(self):
        self.assertEqual(normalize_saving(True, 2.0, "produktion")["status"], NICHT_GEPRUEFT)
        self.assertEqual(normalize_saving(2.0, True, "produktion")["status"], NICHT_GEPRUEFT)

    def test_nan_inf_fail_closed(self):
        self.assertEqual(normalize_saving(float("nan"), 2.0, "produktion")["status"], NICHT_GEPRUEFT)
        self.assertEqual(normalize_saving(2.0, float("inf"), "produktion")["status"], NICHT_GEPRUEFT)

    def test_kein_string_wert(self):
        self.assertEqual(normalize_saving("10", 2.0, "produktion")["status"], NICHT_GEPRUEFT)

    def test_einheit_case_insensitive(self):
        self.assertEqual(normalize_saving(4.0, 2.0, " Service_Level ")["status"], NORMALIZED)

    def test_negativer_saving_wert_erlaubt(self):
        # Negative Einsparung (Mehraufwand) ist ein ehrliches Ergebnis, kein Fehler
        r = normalize_saving(-6.0, 2.0, "produktion")
        self.assertEqual(r["status"], NORMALIZED)
        self.assertAlmostEqual(r["normalized_value"], -3.0)


class FensterTest(unittest.TestCase):
    def test_volle_ueberdeckung_ok(self):
        pruefe_fenster(S0, S1, W0, W1)  # wirft nicht

    def test_luecke_fail_closed(self):
        with self.assertRaises(WorkloadNennerError):
            pruefe_fenster("2026-11-30T04:00:00+00:00", S1, W0, W1)

    def test_naive_zeitstempel_verworfen(self):
        with self.assertRaises(WorkloadNennerError):
            pruefe_fenster("2026-11-30T06:00:00", S1, W0, W1)

    def test_ende_vor_start(self):
        with self.assertRaises(WorkloadNennerError):
            pruefe_fenster(S1, S0, W0, W1)


class EvaluateTest(unittest.TestCase):
    def test_komplett_normalisiert(self):
        r = evaluate(_saving(8.0), _workload(4.0))
        self.assertEqual(r["status"], NORMALIZED)
        self.assertAlmostEqual(r["normalized_value"], 2.0)
        self.assertEqual(r["format"], FORMAT_VERSION)
        self.assertEqual(r["review_status"], REVIEW_STATUS)

    def test_fensterluecke_nicht_geprueft(self):
        r = evaluate({"saving_start": "2026-11-30T04:00:00+00:00", "saving_end": S1, "saving_value": 8.0}, _workload(4.0))
        self.assertEqual(r["status"], NICHT_GEPRUEFT)
        self.assertIn("grund", r)

    def test_nenner_fehlt_nicht_geprueft(self):
        r = evaluate(_saving(8.0), {"workload_start": W0, "workload_end": W1, "einheit": "produktion"})
        self.assertEqual(r["status"], NICHT_GEPRUEFT)

    def test_kein_dict_rejected(self):
        with self.assertRaises(WorkloadNennerError):
            evaluate(None, _workload(1.0))


class PinTest(unittest.TestCase):
    def test_protocol_abschnitt4_einheiten_verriegelt(self):
        self.assertEqual(tuple(sorted(ALLOWED_UNITS)), ("belegung", "produktion", "service_level"))

    def test_reuse_pin_kein_zweites_savings_modul(self):
        import controller.workload_nenner as m
        with open(m.__file__, encoding="utf-8") as f:
            quelle = f.read()
        self.assertIn("impact.py / net_saving.py", quelle)
        self.assertIn("NO_DUPLICATE_SYSTEMS", quelle)
        self.assertIn("NICHT_GEPRUEFT", quelle)


if __name__ == "__main__":
    unittest.main()
