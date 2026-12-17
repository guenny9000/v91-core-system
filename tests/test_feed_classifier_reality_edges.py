"""Reality-edge tests for the feed classifier, against the REAL module.

These tests pin honest behavior at the boundaries. They deliberately ship
NO fallback implementation: if controller.feed_classifier is absent, the
import must fail loudly instead of testing a shadow copy of the logic
(KEINE_FIKTIVEN_NACHWEISE; SYNTHETIC_PASS != EVIDENCE).
"""
from __future__ import annotations

import copy

import pytest

from controller.feed_classifier import classify_entry, classify_feed_snapshot


def test_1_negated_peace_message_is_never_a_verified_fact():
    """KNOWN LIMITATION, pinned honestly: the classifier is descriptive and
    does not detect negation. A negated or failed peace headline still
    produces a 'frieden' keyword hit, but it must never be presented as a
    verified fact."""
    result = classify_entry({
        "titel": "Waffenstillstand gescheitert - keine Verhandlung",
        "beschreibung": "Friedensgespraeche ohne Ergebnis",
    })
    assert "frieden" in result["kategorien"]
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert "tatsache_bestaetigt" not in result


def test_2_original_entry_data_is_preserved():
    original = {
        "id": "msg-42",
        "titel": "Wasserversorgung stabilisiert",
        "beschreibung": "Lokaler Puffer geprueft",
        "custom_meta": {"region": "Vogelsberg", "seq": 7},
    }
    before = copy.deepcopy(original)
    result = classify_entry(original)
    assert original == before
    assert result["id"] == "msg-42"
    assert result["custom_meta"] == {"region": "Vogelsberg", "seq": 7}
    assert result is not original


def test_3_invalid_entries_fail_closed():
    with pytest.raises(ValueError):
        classify_entry(None)
    with pytest.raises(ValueError):
        classify_entry("ungueltig")
    with pytest.raises(ValueError):
        classify_entry({"titel": 123, "beschreibung": "x"})
    empty = classify_entry({})
    assert empty["klassifizierungs_status"] == "UNBEKANNT"
    assert empty["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"


def test_4_unavailable_snapshot_is_returned_unclassified():
    snapshot = {
        "datenfeed": "NICHT_VERFUEGBAR",
        "eintraege": [{"titel": "Frieden vereinbart"}],
    }
    before = copy.deepcopy(snapshot)
    result = classify_feed_snapshot(snapshot)
    assert snapshot == before
    assert result["datenfeed"] == "NICHT_VERFUEGBAR"
    assert result["eintraege"] == before["eintraege"]
    assert "klassifizierungs_statistik" not in result
    assert result["eintraege"][0].get("kategorien") is None
    with pytest.raises(ValueError):
        classify_feed_snapshot({"datenfeed": "VERFUEGBAR_READONLY"})


def test_5_keyword_hit_is_never_a_confirmed_fact():
    result = classify_entry({
        "titel": "Abkommen gemeldet",
        "beschreibung": "Erste Meldung ohne Gegenpruefung",
    })
    assert result["keyword_treffer"].get("frieden") == ["abkommen"]
    assert result["klassifizierungs_status"] == "KATEGORISIERT"
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert "tatsache_bestaetigt" not in result
    assert "prioritaet" not in result
