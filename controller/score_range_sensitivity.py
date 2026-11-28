"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Score-Range-Sensitivitaet: ehrliche Klassifikation von Score-INTERVALLEN
statt Punkt-Schaetzern (Range-Regel, aufgenommen aus einem Fremd-Entwurf
28.11.2026, siehe docs/V91-FREMDBEITRAG-KONFLIKT-RISK-EINORDNUNG.md).

Anlass und REUSE-Charakter: Der Fremd-Entwurf klassifizierte Punkt-
Eingaben (ohne Unsicherheitsband) in binaere Stufen (STRAINED/CRITICAL)
und schlug vor, Gewichte so zu kalibrieren, dass gewuenschte Stufen
herauskommen. Beides ist hier abgelehnt und stattdessen die ehrliche
Kernregel gehoben: ein Score, dessen Unsicherheitsintervall eine
Schwelle ueberstreicht, wird NICHT auf das Extrem gerundet, sondern
UNKNOWN genannt.

Vertrag (fail-closed, formel-agnostisch):
- classify_score_range(score_min, score_max, thresholds) verlangt
  0 <= score_min <= score_max <= 1 sowie sortierte Schwellen im
  Bereich (0, 1]; sonst Fehler (kein heimliches Sortieren, keine
  Stummschaltung).
- Liegt das Intervall KOMPLETT unter der ersten Schwelle, gilt die
  mildeste Stufe ROBUST; komplett ueber der hoechsten Schwelle gilt
  die staerkste Stufe; sonst: UNKNOWN, wenn das Intervall IRGENDEINE
  Schwelle ueberstreicht (auch wenn beide Enden verschiedene Stufen
  zeigen: UNKNOWN ist ehrlicher als jede Auswahl).
- Ein Intervall, das eine Schwelle nur beruehrt (score_max == Schwelle),
  zaehlt als ueberstreicht -> UNKNOWN (Grenzfall != bewiesen).
- KEINE Score-Formel, KEINE Daten, KEINE Gewichte in diesem Modul:
  wer rechnet, liefert das Intervall selbst (REUSE: kuenftige Score-
  Module geben z. B. Bootstrap-/Kalibrierungsintervalle her).

Ehrliche Grenzen (bewusst, keine Luecken):
- UNKNOWN != PASS: UNKNOWN ist ein ehrlicher Zwischenstand, keine
  Freigabe und keine Alarmstufe.
- RANGE != MESSUNG: Intervallgrenzen sind Angaben des Aufrufers;
  deren Zustandekommen (Schaetzung, Bootstrap, Kalibrierung) bleibt
  Aufrufer-Pflicht und ist hier NICHT_GEPRUEFT.
- KEIN Netz, kein Daemon, keine Realweltswirkung (SCRIPTED != RUNNING).
"""
from __future__ import annotations

from typing import Dict, List, Sequence

MILDEST_STUFE = "ROBUST"
UNKNOWN_STUFE = "UNKNOWN"


class ScoreRangeError(RuntimeError):
    """Range-Klassifikation kann nicht ehrlich ausgefuehrt werden (fail-closed)."""


def _validate_thresholds(thresholds: Sequence[float]) -> List[float]:
    if not isinstance(thresholds, (list, tuple)):
        raise ScoreRangeError("thresholds must be a list or tuple")
    if not thresholds:
        raise ScoreRangeError("thresholds must not be empty")
    values: List[float] = []
    for value in thresholds:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ScoreRangeError(f"threshold {value!r} must be a real number")
        value_f = float(value)
        if value_f != value_f or value_f in (float("inf"), float("-inf")):
            raise ScoreRangeError(f"threshold {value!r} must be finite")
        if not 0.0 < value_f <= 1.0:
            raise ScoreRangeError(
                f"threshold {value_f} outside the valid range (0, 1]"
            )
        values.append(value_f)
    if values != sorted(values):
        raise ScoreRangeError(
            "thresholds must be sorted ascending (fail-closed, no silent reordering)"
        )
    if len(set(values)) != len(values):
        raise ScoreRangeError("thresholds must be distinct")
    return values


def stufen_fuer(thresholds: Sequence[float]) -> int:
    """Anzahl der Stufen zu sortierten Schwellen (mildeste bis staerkste)."""
    return len(_validate_thresholds(thresholds)) + 1


def classify_score_range(
    score_min: float,
    score_max: float,
    thresholds: Sequence[float],
    level_names: Sequence[str],
) -> Dict[str, object]:
    """Ehrliche Klassifikation eines Score-INTERVALLS gegen Schwellen.

    - score_min/score_max: Intervallgrenzen in [0, 1], score_min <= score_max.
    - thresholds: aufsteigend, in (0, 1], paarweise verschieden.
    - level_names: genau len(thresholds) + 1 Namen: [mildeste Stufe,
      Stufe je Schwelle..., staerkste Stufe].
    Rueckgabe: {"stufe": <Name> oder "UNKNOWN", "grund": ...} mit
    Begrundung; UNKNOWN, sobald das Intervall eine Schwelle ueberstreicht.
    """
    checked = _validate_thresholds(thresholds)
    if not isinstance(level_names, (list, tuple)) or len(level_names) != len(checked) + 1:
        raise ScoreRangeError(
            "level_names needs exactly len(thresholds) + 2 entries "
            "(mildeste Stufe, je Schwelle, staerkste Stufe)"
        )
    for name in level_names:
        if not isinstance(name, str) or not name.strip() or name == UNKNOWN_STUFE:
            raise ScoreRangeError(f"level name {name!r} invalid (non-empty, != UNKNOWN)")
    for value in (score_min, score_max):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ScoreRangeError(f"score bound {value!r} must be a real number")
        if value != value or value in (float("inf"), float("-inf")):
            raise ScoreRangeError(f"score bound {value!r} must be finite")
        if not 0.0 <= value <= 1.0:
            raise ScoreRangeError(f"score bound {value} outside [0, 1]")
    score_min_f, score_max_f = float(score_min), float(score_max)
    if score_min_f > score_max_f:
        raise ScoreRangeError("score_min must not exceed score_max")

    crossed = [t for t in checked if score_min_f < t <= score_max_f]
    if crossed:
        return {
            "stufe": UNKNOWN_STUFE,
            "grund": (
                f"interval [{score_min_f}, {score_max_f}] crosses threshold(s) "
                f"{crossed}; UNKNOWN ist ehrlicher als jede Extremwahl"
            ),
        }
    index = 0
    for position, threshold in enumerate(checked):
        if score_min_f >= threshold:
            index = position + 1
    stufe = level_names[index]
    return {
        "stufe": stufe,
        "grund": (
            f"interval [{score_min_f}, {score_max_f}] lies completely within "
            f"level '{stufe}' (keine Schwelle ueberstrichen)"
        ),
    }
