"""Negation-context tests (Issue #839) against the real controller.feed_classifier.

Negation metadata is descriptive context only. It never verifies a fact,
never removes a category hit, and never becomes a priority verdict.
"""
from __future__ import annotations

import copy

import pytest

from controller.feed_classifier import (
    NEGATION_TERMS,
    RULE_VERSION,
    classify_entry,
    classify_feed_snapshot,
)


def test_1_negated_peace_message_is_marked_not_verified_as_context():
    result = classify_entry({
        "titel": "Waffenstillstand gescheitert - keine Verhandlung",
        "beschreibung": "Friedensgespraeche ohne Ergebnis",
    })
    # Descriptive rule unchanged: the category hit itself stays.
    assert "frieden" in result["kategorien"]
    # New transparent context: negation is visible, not silently ignored.
    assert result["negationskontext"] is True
    assert "gescheitert" in result["negations_treffer"]
    assert "keine" in result["negations_treffer"]
    assert "ohne" in result["negations_treffer"]
    # The context mark is NOT a fact verdict.
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert "tatsache_bestaetigt" not in result
    assert "tatsache_widerlegt" not in result
    assert result["klassifizierungs_regel_version"] == "1.1.0"


def test_2_negated_conflict_message_is_marked_but_category_stays():
    result = classify_entry({
        "titel": "No war announced, agreement failed",
        "beschreibung": "Deeskalation ohne Rueckzug geplant, negotiation rejected",
    })
    assert "konflikt" in result["kategorien"]
    assert "frieden" in result["kategorien"]
    assert result["negationskontext"] is True
    assert "no" in result["negations_treffer"]
    assert "failed" in result["negations_treffer"]
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"


def test_3_positive_message_has_no_negation_context():
    result = classify_entry({
        "titel": "Waffenstillstand vereinbart",
        "beschreibung": "Verhandlungen erfolgreich abgeschlossen",
    })
    assert "frieden" in result["kategorien"]
    assert result["negationskontext"] is False
    assert result["negations_treffer"] == []
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"


def test_4_false_positive_probes_are_not_negations():
    # Whole-word matching must not fire on substrings or benign phrases.
    result = classify_entry({
        "titel": "Abkommen ohne Vorbehalt unterzeichnet",
        "beschreibung": "Versorgung noetig, dennoch zugesagt",
    })
    # "ohne" here is a true term hit (documented limitation: the list is
    # open and intentionally not semantic); the probe guards that
    # benign words like "noetig" or "dennoch" do NOT count as negations.
    assert result["negations_treffer"] == ["ohne"]
    assert "noetig" not in result["negations_treffer"]
    assert "dennoch" not in result["negations_treffer"]


def test_5_unknown_entry_without_negations_stays_clean():
    result = classify_entry({"titel": "Lokales Fest", "beschreibung": "Musik"})
    assert result["kategorien"] == []
    assert result["negationskontext"] is False
    assert result["klassifizierungs_status"] == "UNBEKANNT"


def test_6_original_entry_is_not_mutated_and_fields_survive():
    original = {
        "id": "msg-77",
        "titel": "Verhandlung geplatzt",
        "beschreibung": "Abkommen abgelehnt",
        "custom_meta": {"seq": 3},
    }
    before = copy.deepcopy(original)
    result = classify_entry(original)
    assert original == before
    assert result is not original
    assert result["id"] == "msg-77"
    assert result["negationskontext"] is True


@pytest.mark.parametrize("bad", [None, "ungueltig", 123, [], {"titel": None}, {"beschreibung": 9}])
def test_7_malformed_entries_fail_closed(bad):
    with pytest.raises(ValueError):
        classify_entry(bad)


def test_8_snapshot_stats_count_negation_context():
    snapshot = {
        "datenfeed": "VERFUEGBAR_READONLY",
        "eintraege": [
            {"titel": "Frieden vereinbart", "beschreibung": "Abkommen gilt"},
            {"titel": "Waffenstillstand gescheitert", "beschreibung": "kein Fortschritt"},
        ],
    }
    result = classify_feed_snapshot(snapshot)
    stats = result["klassifizierungs_statistik"]
    assert stats["gesamt"] == 2
    assert stats["negationskontext"] == 1
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"


def test_9_unavailable_snapshot_unchanged_and_no_negation_fields():
    snapshot = {"datenfeed": "NICHT_VERFUEGBAR", "eintraege": [{"titel": "kein Zugriff"}]}
    before = copy.deepcopy(snapshot)
    result = classify_feed_snapshot(snapshot)
    assert result == before
    assert result is not snapshot
    assert "negationskontext" not in result["eintraege"][0]


def test_10_rule_version_and_terms_are_pinned():
    assert RULE_VERSION == "1.1.0"
    assert NEGATION_TERMS == (
        "kein", "keine", "nicht", "gescheitert", "geplatzt",
        "abgelehnt", "ohne", "scheitert", "failed", "no",
    )
    for term in NEGATION_TERMS:
        assert isinstance(term, str) and term
