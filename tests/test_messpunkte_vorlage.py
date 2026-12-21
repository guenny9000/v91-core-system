"""Pinnende Tests fuer docs/V91-MESSPUNKTE-VORLAGE.md (Issue #815/#101-Vorbereitung).

Vertrag: NA ist nie 0, kein erfundener Messwert, keine erfundene Installation.
"""
from __future__ import annotations

import re
from pathlib import Path

DOC = Path(__file__).resolve().parents[1] / "docs" / "V91-MESSPUNKTE-VORLAGE.md"


def _text() -> str:
    return DOC.read_text(encoding="utf-8")


def _norm() -> str:
    return re.sub(r"\s+", " ", _text())


def test_doc_exists_and_is_ascii_pure() -> None:
    _text().encode("ascii")


def test_na_is_never_zero() -> None:
    t = _norm()
    assert "NA" in t
    assert "nie als 0" in t
    assert "nicht geschaetzt" in t


def test_every_measurement_point_has_id_unit_source() -> None:
    rows = [line for line in _text().splitlines() if line.startswith("| VB-")]
    assert len(rows) == 6
    for row in rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        assert len(cells) == 5, row
        assert all(cells), row
        assert cells[0].startswith("VB-")


def test_no_invented_measurements_and_no_scripts_claimed() -> None:
    t = _norm()
    assert "Vorlage" in t
    assert "keine installierte Messung" in t
    assert "messe_energie.ps1" not in t
    assert "Alle Messpunkte: NA" in t


def test_betreiber_task_and_no_external_effect_claim() -> None:
    t = _norm()
    assert "Betreiber-Aufgabe" in t
    assert "WIRKUNG AUSSEN" in t
