"""Reality-edge tests using the real controller.feed_classifier API.

No fallback classifier: an import failure must not be disguised as a pass.
Keyword categorization is not independent verification of facts.
"""
from __future__ import annotations

import copy

import pytest

from controller.feed_classifier import classify_entry, classify_feed_snapshot


def test_1_negated_peace_message_is_not_verified():
    result = classify_entry({
        "titel": "Waffenstillstand gescheitert - keine Verhandlung",
        "beschreibung": "Friedensgespraeche ohne Ergebnis",
    })
    # Known limitation: descriptive matching is NOT semantic negation detection.
    assert "frieden" in result["kategorien"]
    assert "waffenstillstand" in result["keyword_treffer"]["frieden"]
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert "tatsache_bestaetigt" not in result


def test_2_original_entry_is_not_mutated_and_fields_survive():
    original = {
        "id": "msg-42",
        "titel": "Wasserversorgung stabilisiert",
        "beschreibung": "Lokaler Puffer geprueft",
        "custom_meta": {"region": "Vogelsberg", "seq": 7},
    }
    before = copy.deepcopy(original)
    result = classify_entry(original)
    assert original == before
    assert result is not original
    for key, value in before.items():
        assert result[key] == value
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"


@pytest.mark.parametrize("bad", [None, "ungueltig", 123, [], {"titel": None}, {"beschreibung": 71}])
def test_3_malformed_entries_fail_closed(bad):
    with pytest.raises(ValueError):
        classify_entry(bad)


def test_4_unavailable_snapshot_is_not_classified():
    snapshot = {
        "datenfeed": "NICHT_VERFUEGBAR",
        "eintraege": [{"titel": "Frieden vereinbart"}],
    }
    before = copy.deepcopy(snapshot)
    result = classify_feed_snapshot(snapshot)
    assert snapshot == before
    assert result == before
    assert result is not snapshot
    assert "klassifizierungs_statistik" not in result
    assert "kategorien" not in result["eintraege"][0]
    with pytest.raises(ValueError):
        classify_feed_snapshot({"datenfeed": "VERFUEGBAR_READONLY"})


def test_5_keyword_hit_never_becomes_confirmed_fact():
    result = classify_feed_snapshot({
        "datenfeed": "VERFUEGBAR_READONLY",
        "eintraege": [{"titel": "Abkommen gemeldet", "beschreibung": "Ohne Gegenpruefung"}],
    })
    assert result["klassifizierungs_statistik"]["gesamt"] == 1
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    entry = result["eintraege"][0]
    assert entry["keyword_treffer"]["frieden"] == ["abkommen"]
    assert entry["klassifizierungs_methode"] == "DETERMINISTISCHE_KEYWORD_REGELN"
    assert entry["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert "tatsache_bestaetigt" not in entry
    assert "prioritaet" not in entry
