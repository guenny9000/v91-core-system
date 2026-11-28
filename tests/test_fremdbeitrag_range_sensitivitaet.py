"""Tests fuer die Fremdbeitrag-Einordnung Konflikt-Risk-Tipping-Point
(28.11.2026) und die Range-Sensitivitaetsregel
(controller/score_range_sensitivity.py).

Ehrliche Einordnung dieser Tests:
- SYNTHETISCH != MESSUNG: Die hier verwendeten Staatencase-Zahlen sind
  BEHAUPTUNGEN des Fremd-Agenten (BEHAUPTET != BELEGT, NICHT_GEPRUEFT).
  Die Tests pinnen die ARITHMETIK-KONSISTENZ dieser Behauptung unter
  der angegebenen Skizzenformel - KEINE realen Daten, KEINE reale
  Klassifikation, KEINE Prognose.
- Die Skizzenformel ist selbst KEIN V91-Bestandteil; sie wird hier
  nur nachgerechnet, um die Fremd-Analyse ehrlich einzuordnen.
- Doku-pinnende Tests pruefen die Phrasen der Einordnung (Regel #547:
  umbruch-normalisiert, re.sub \\s+).
"""
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from controller.score_range_sensitivity import (  # noqa: E402
    ScoreRangeError,
    classify_score_range,
    stufen_fuer,
)

DOC = (
    pathlib.Path(__file__).resolve().parents[1]
    / "docs"
    / "V91-FREMDBEITRAG-KONFLIKT-RISK-EINORDNUNG.md"
)

# --- Skizzenformel des Fremd-Agenten (BEHAUPTET, SYNTHETISCH) ---------


def fremd_risk(gini: float, gov: float, stress: float) -> float:
    """Skizzenformel NUR zum Nachrechnen der Fremd-Behauptung."""
    return gini * 0.3 + max(0.0, (40.0 - gov) / 40.0) * 0.4 + stress * 0.3


class FremdBehauptungsKonsistenzTests(unittest.TestCase):
    """Pinned: die zitierten Werte folgen arithmetisch aus der Skizze.

    Konsistenz != Wahrheit (GIGO): die Eingaben sind NICHT_GEPRUEFT.
    """

    def test_hauptfaelle_konsistent(self) -> None:
        # (name, gini, gov, stress, behaupteter risk, behauptete stufe)
        faelle = [
            ("Haiti", 0.60, 8.0, 0.88, 0.764),
            ("Somalia", 0.45, 10.0, 0.95, 0.720),
            ("Suedsudan", 0.46, 10.0, 0.93, 0.717),
            ("Jemen", 0.55, 12.0, 0.92, 0.721),
            ("Niger", 0.44, 15.0, 0.92, 0.658),
            ("Sudan", 0.35, 14.0, 0.87, 0.626),
            ("Afghanistan", 0.29, 12.0, 0.85, 0.622),
            ("Vietnam", 0.35, 30.0, 0.70, 0.415),
            ("Deutschland", 0.31, 85.0, 0.20, 0.153),
        ]
        for name, gini, gov, stress, behauptet in faelle:
            self.assertAlmostEqual(
                fremd_risk(gini, gov, stress),
                behauptet,
                places=3,
                msg=f"{name}: behaupteter Wert {behauptet} inkonsistent (SYNTHETISCH)",
            )

    def test_tippingschwellen_der_drei_detailfaelle(self) -> None:
        # Behauptete Kipp-Schwellen: Governance <= 9 (Haiti), <= 7
        # (Somalia), <= 6 (Suedsudan) fuer CRITICAL (>= 0.75).
        faelle = [
            ("Haiti", 0.60, 0.88, 9),
            ("Somalia", 0.45, 0.95, 7),
            ("Suedsudan", 0.46, 0.93, 6),
        ]
        for name, gini, stress, kritische_gov in faelle:
            self.assertGreaterEqual(
                fremd_risk(gini, kritische_gov, stress), 0.75,
                msg=f"{name}: gov={kritische_gov} muesste CRITICAL sein",
            )
            self.assertLess(
                fremd_risk(gini, kritische_gov + 1, stress), 0.75,
                msg=f"{name}: gov={kritische_gov + 1} muesste unterhalb liegen",
            )

    def test_gini_und_stress_tipping_behauptungen(self) -> None:
        # Behauptet: Somalia kippt bei Gini >= 0.55 (0.750) und bei
        # Stress >= 1.0 (unklar, Formel erlaubt >1 nicht zu pruefen:
        # nur Gini hier konsistent gepinnt).
        self.assertAlmostEqual(fremd_risk(0.55, 10.0, 0.95), 0.750, places=3)
        self.assertLess(fremd_risk(0.54, 10.0, 0.95), 0.75)


class RangeSensitivitaetsRegelTests(unittest.TestCase):
    """Range-Regel: UNKNOWN statt Extrem, wenn Intervall Schwelle streift."""

    THRESHOLDS = [0.50, 0.75]
    NAMEN = ["ROBUST", "STRAINED", "CRITICAL"]

    def test_komplett_unter_erster_schwelle(self) -> None:
        result = classify_score_range(0.10, 0.40, self.THRESHOLDS, self.NAMEN)
        self.assertEqual(result["stufe"], "ROBUST")

    def test_komplett_zwischen_den_schwellen(self) -> None:
        result = classify_score_range(0.55, 0.70, self.THRESHOLDS, self.NAMEN)
        self.assertEqual(result["stufe"], "STRAINED")

    def test_komplett_ueber_hoechster_schwelle(self) -> None:
        result = classify_score_range(0.80, 0.95, self.THRESHOLDS, self.NAMEN)
        self.assertEqual(result["stufe"], "CRITICAL")

    def test_ueberstreicht_schwelle_unknown(self) -> None:
        result = classify_score_range(0.45, 0.60, self.THRESHOLDS, self.NAMEN)
        self.assertEqual(result["stufe"], "UNKNOWN")
        self.assertIn("crosses", result["grund"])

    def test_beruehrt_schwelle_zaehlt_ueberstrichen(self) -> None:
        # Grenzfall != bewiesen: score_max == Schwelle -> UNKNOWN.
        result = classify_score_range(0.70, 0.75, self.THRESHOLDS, self.NAMEN)
        self.assertEqual(result["stufe"], "UNKNOWN")

    def test_beide_enden_verschiedene_stufen_unknown(self) -> None:
        result = classify_score_range(0.40, 0.80, self.THRESHOLDS, self.NAMEN)
        self.assertEqual(result["stufe"], "UNKNOWN")

    def test_punktintervall_erlaubt(self) -> None:
        # Punktwert als entartetes Intervall ist zulassig (min == max).
        result = classify_score_range(0.76, 0.76, self.THRESHOLDS, self.NAMEN)
        self.assertEqual(result["stufe"], "CRITICAL")

    def test_fail_closed_ungueltige_eingaben(self) -> None:
        with self.assertRaises(ScoreRangeError):
            classify_score_range(0.8, 0.4, self.THRESHOLDS, self.NAMEN)
        with self.assertRaises(ScoreRangeError):
            classify_score_range(0.1, 0.2, [], self.NAMEN)
        with self.assertRaises(ScoreRangeError):
            classify_score_range(0.1, 0.2, [0.75, 0.50], self.NAMEN)
        with self.assertRaises(ScoreRangeError):
            classify_score_range(0.1, 0.2, [0.5, 0.5], self.NAMEN)
        with self.assertRaises(ScoreRangeError):
            classify_score_range(-0.1, 0.2, self.THRESHOLDS, self.NAMEN)
        with self.assertRaises(ScoreRangeError):
            classify_score_range(0.1, 1.2, self.THRESHOLDS, self.NAMEN)
        with self.assertRaises(ScoreRangeError):
            classify_score_range(float("nan"), 0.2, self.THRESHOLDS, self.NAMEN)
        with self.assertRaises(ScoreRangeError):
            classify_score_range(0.1, 0.2, [0.0, 0.75], self.NAMEN)
        with self.assertRaises(ScoreRangeError):
            classify_score_range(0.1, 0.2, [0.5, 0.75, 0.9], self.NAMEN)

    def test_stufenanzahl(self) -> None:
        self.assertEqual(stufen_fuer([0.50, 0.75]), 3)
        self.assertEqual(stufen_fuer([0.9]), 2)


class EinordnungsDokuTests(unittest.TestCase):
    """Doku-pinnend (Regel #547: umbruch-normalisiert)."""

    def _normalisiert(self) -> str:
        return re.sub(r"\s+", " ", DOC.read_text(encoding="utf-8"))

    def test_doku_existiert_und_verortet_fremdbeitrag(self) -> None:
        self.assertTrue(DOC.exists())
        text = self._normalisiert()
        self.assertIn("FREMDBEITRAG != V91-MESSUNG", text)
        self.assertIn("NICHT_GEPRUEFT", text)
        self.assertIn("BEHAUPTET != BELEGT", text)
        self.assertIn("SYNTHETISCH != MESSUNG", text)

    def test_doku_zeigt_module_nicht_im_bestand(self) -> None:
        text = self._normalisiert()
        self.assertIn(
            "existieren in KEINEM der vier V91-Repos", text,
        )
        self.assertIn("Daten aus bestehenden Faellen", text)

    def test_doku_lehnt_ergebnisorientierte_kalibrierung_ab(self) -> None:
        text = self._normalisiert()
        self.assertIn(
            "V91 kalibriert NIE auf gewuenschte Labels", text,
        )
        self.assertIn("LABEL-INGENIEURING", text)
        self.assertIn("CLAIM != EVIDENCE", text)

    def test_doku_kanonisiert_range_regel(self) -> None:
        text = self._normalisiert()
        self.assertIn("Range-Sensitivitaetsregel", text)
        self.assertIn("UNKNOWN != PASS", text)
        self.assertIn("GRENZFALL != BEWIESEN", text)
        self.assertIn("KLASSIFIKATION != AUTORITAET", text)


if __name__ == "__main__":
    unittest.main()
