"""Regression coverage for descriptive negation metadata (not semantic truth).

V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
"""
from __future__ import annotations

import copy

import pytest

from controller.feed_classifier import classify_entry, classify_feed_snapshot


@pytest.mark.parametrize("title,expected", [
    ("Kein Waffenstillstand vereinbart", True),
    ("Ceasefire failed", True),
    ("Waffenstillstand vereinbart", False),
    ("Snowfall und Friedensgespraech", False),
])
def test_negation_terms_are_whole_words_not_substrings(title, expected):
    result = classify_entry({"titel": title, "beschreibung": ""})
    assert result["negationskontext"] is expected
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert "tatsache_bestaetigt" not in result


def test_negated_peace_remains_descriptive_not_verified():
    result = classify_entry({
        "titel": "Waffenstillstand gescheitert",
        "beschreibung": "Keine Verhandlung",
    })
    assert "frieden" in result["kategorien"]
    assert result["negationskontext"] is True
    assert "gescheitert" in result["negations_treffer"]
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert "prioritaet" not in result


def test_snapshot_negation_count_and_input_immutability():
    snapshot = {"datenfeed": "VERFUEGBAR_READONLY", "eintraege": [
        {"titel": "Kein Waffenstillstand", "beschreibung": ""},
        {"titel": "Frieden vereinbart", "beschreibung": ""},
    ]}
    original = copy.deepcopy(snapshot)
    result = classify_feed_snapshot(snapshot)
    assert snapshot == original
    assert result["klassifizierungs_statistik"]["gesamt"] == 2
    assert result["klassifizierungs_statistik"]["negationskontext"] == 1
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"


def test_unavailable_feed_has_no_invented_statistics():
    snapshot = {"datenfeed": "NICHT_VERFUEGBAR", "eintraege": []}
    result = classify_feed_snapshot(snapshot)
    assert result == snapshot
    assert "klassifizierungs_statistik" not in result
