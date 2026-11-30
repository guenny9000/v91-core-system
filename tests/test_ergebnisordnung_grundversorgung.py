"""Tests fuer docs/V91-ERGEBNISORDNUNG-GRUNDVERSORGUNG.md (30.11.2026).

Pinnt die Betreiber-Leitlinie an den ECHTEN Code (impact.py,
hard_off_controller.py) und verriegelt die Reichweiten-Grenzen
als Negativ-Sonden (keine Abschaltliste fuer fremde Systeme).
Doku-Pins sind whitespace-normalisiert (re.sub \\s+).
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

DOC = Path(__file__).resolve().parents[1] / "docs/V91-ERGEBNISORDNUNG-GRUNDVERSORGUNG.md"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text)


def _doc() -> str:
    return _norm(DOC.read_text(encoding="ascii"))


def test_doku_ascii_pure_und_vorhanden():
    assert DOC.exists()
    DOC.read_text(encoding="ascii")


def test_co2_nur_mit_quelle_pinned():
    d = _doc()
    assert "co2_factor_kg_per_unit" in d
    assert "co2_factor_source" in d
    assert "NICHT_GEPRUEFT" in d


def test_grundversorgung_vor_einsparung_pinned():
    d = _doc()
    assert "GRUNDVERSORGUNG VOR EINSPARUNG" in d
    assert "KEIN_ERGEBNIS" in d
    assert "keine blinde Abschaltung" in d


def test_heilen_vor_isolieren_treppe_pinned():
    d = _doc()
    for stufe in ("1. REPARIEREN", "2. HEILEN", "3. ISOLIEREN",
                  "4. ENTSORGEN"):
        assert stufe in d
    assert "ISOLATE_NOT_DESTROY" in d


def test_keine_abschaltliste_fuer_fremde_systeme():
    d = _doc()
    assert "KEINE Abschalt- oder Abschaffungsziele" in d
    assert "Keine Machtuebernahme ohne demokratische Legitimation" in d
    assert "REVIEW-OBJEKTE" in d
    assert "V91-REVIEW-OBJEKT-KRIEG-BALLAST-PURGE.md" in d
    # Negative Sonde: keine Ziel-Liste mit Bundesregierung/Ukraine als
    # Eingriffsziele, sondern nur als Review-Objekte aufgefuehrt.
    assert "Eingriffsziele" not in d


def test_toetungssperre_unberuehrt():
    d = _doc()
    assert "PR #446" in d
    assert "ausnahmslos" in d


def test_impact_py_verlangt_co2_quelle():
    # Echter Code-Pin: impact.py verweigert CO2-Faktor ohne Quelle.
    from impact import compute_impact  # controller auf sys.path (wie test_impact.py)
    rows = [{"timestamp": "2026-11-01T00:%02d:00+00:00" % i,
             "value": float(v), "source_type": "direct_sensor"}
            for i, v in enumerate([100, 101, 99, 100, 102, 98])]
    after = [{"timestamp": "2026-11-02T00:%02d:00+00:00" % i,
              "value": float(v), "source_type": "direct_sensor"}
             for i, v in enumerate([80, 81, 79, 80, 82, 78])]
    try:
        compute_impact("verbrauch", rows, after, "kWh",
                       co2_factor_kg_per_unit=0.4)
    except ValueError as exc:
        assert "co2_source" in str(exc)
    else:
        raise AssertionError("impact.py muss CO2-Faktor ohne Quelle verweigern")


def test_impact_py_co2_mit_quelle_liefert_feld():
    from impact import compute_impact  # controller auf sys.path (wie test_impact.py)
    rows = [{"timestamp": "2026-11-01T00:%02d:00+00:00" % i,
             "value": float(v), "source_type": "direct_sensor"}
            for i, v in enumerate([100, 101, 99, 100, 102, 98])]
    after = [{"timestamp": "2026-11-02T00:%02d:00+00:00" % i,
              "value": float(v), "source_type": "direct_sensor"}
             for i, v in enumerate([80, 81, 79, 80, 82, 78])]
    r = compute_impact("verbrauch", rows, after, "kWh",
                        co2_factor_kg_per_unit=0.4,
                        co2_source="Betreiber-Angabe 2026")
    assert r["status"] in ("VALID", "NO_IMPROVEMENT")
    assert r["co2_change_kg_per_sample"] == 8.0
    assert r["co2_factor_source"] == "Betreiber-Angabe 2026"


def test_hard_off_kernlastschutz_quelle_pinned():
    src = (Path(__file__).resolve().parents[1]
           / "controller/hard_off_controller.py").read_text(encoding="utf-8")
    assert "Kernlast-Schutz: Grundversorgung ON" in src
