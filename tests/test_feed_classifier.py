"""Tests for descriptive, non-verifying feed keyword classification."""
from __future__ import annotations

import copy

import pytest

from controller.feed_classifier import (
    RULE_VERSION,
    classify_entry,
    classify_feed_snapshot,
)


def test_peace_and_conflict_can_coexist_without_priority_verdict():
    entry = {
        "titel": "Waffenstillstand nach Angriffen vereinbart",
        "beschreibung": "Weitere Verhandlungen beginnen.",
        "status": "UNGEPRUEFTER_KANDIDAT",
    }
    result = classify_entry(entry)
    assert result["kategorien"] == ["frieden", "konflikt"]
    assert result["keyword_treffer"]["frieden"]
    assert result["keyword_treffer"]["konflikt"]
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert result["klassifizierungs_status"] == "KATEGORISIERT"
    assert result["klassifizierungs_regel_version"] == RULE_VERSION
    assert "prioritaet" not in result


def test_renewable_energy_is_tagged_as_infrastructure():
    result = classify_entry({"titel": "Neue Solaranlage im Dorf eingeweiht"})
    assert result["kategorien"] == ["infrastruktur"]


def test_overlapping_categories_are_supported():
    result = classify_entry({
        "titel": "Humanitaere Hilfe nach Ueberschwemmung",
        "beschreibung": "Wasser und medizinische Versorgung werden bereitgestellt.",
    })
    assert "humanitaer" in result["kategorien"]
    assert "natur" in result["kategorien"]
    assert "infrastruktur" in result["kategorien"]


def test_whole_word_matching_avoids_accidental_substrings():
    result = classify_entry({"titel": "Warm-up for a new workflow"})
    assert result["kategorien"] == []
    assert result["klassifizierungs_status"] == "UNBEKANNT"


def test_unknown_entry_is_not_claimed_as_verified():
    result = classify_entry({"titel": "Lokales Kulturereignis"})
    assert result["kategorien"] == []
    assert result["klassifizierungs_status"] == "UNBEKANNT"
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"


def test_entry_is_not_mutated_and_original_fields_are_preserved():
    original = {
        "titel": "Waldschutz und Renaturierung",
        "link": "https://example.org/story",
        "sha256": "abc123",
        "status": "UNGEPRUEFTER_KANDIDAT",
    }
    before = copy.deepcopy(original)
    result = classify_entry(original)
    assert original == before
    for key, value in before.items():
        assert result[key] == value
    assert result is not original


def test_feed_snapshot_classifies_candidates_and_counts_overlaps():
    original = {
        "datenfeed": "VERFUEGBAR_READONLY",
        "kandidaten": [
            {"titel": "Waffenstillstand vereinbart", "status": "UNGEPRUEFTER_KANDIDAT"},
            {"titel": "Neue Solaranlage"},
            {"titel": "Unbekannte Kulturmeldung"},
        ],
    }
    before = copy.deepcopy(original)
    result = classify_feed_snapshot(original)
    assert original == before
    assert result["klassifizierungs_statistik"] == {
        "gesamt": 3,
        "frieden": 1,
        "infrastruktur": 1,
        "natur": 0,
        "humanitaer": 0,
        "konflikt": 0,
        "unbekannt": 1,
        "negationskontext": 0,
    }
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert result["kandidaten"][0]["status"] == "UNGEPRUEFTER_KANDIDAT"


def test_single_feed_response_shape_is_supported():
    result = classify_feed_snapshot({
        "datenfeed": "VERFUEGBAR_READONLY",
        "eintraege": [{"titel": "Waldschutz"}],
    })
    assert result["eintraege"][0]["kategorien"] == ["natur"]


def test_unavailable_snapshot_is_returned_without_classification():
    original = {
        "datenfeed": "NICHT_VERFUEGBAR",
        "echte_meldungen": "NICHT_GEPRUEFT",
        "kandidaten": [],
    }
    result = classify_feed_snapshot(original)
    assert result == original
    assert "klassifizierungs_statistik" not in result


@pytest.mark.parametrize("bad_entry", [None, [], "text", 7])
def test_malformed_entry_fails_closed(bad_entry):
    with pytest.raises(ValueError):
        classify_entry(bad_entry)


def test_non_string_text_fields_fail_closed():
    with pytest.raises(ValueError):
        classify_entry({"titel": 123})


def test_success_snapshot_without_candidate_list_fails_closed():
    with pytest.raises(ValueError):
        classify_feed_snapshot({"datenfeed": "VERFUEGBAR_READONLY"})


def test_non_object_snapshot_fails_closed():
    with pytest.raises(ValueError):
        classify_feed_snapshot([])


def test_negated_peace_statement_is_tagged_but_never_verified():
    # The current keyword rules do not understand negation. The test makes
    # that limitation explicit and prevents a tag from becoming a truth claim.
    result = classify_entry({"titel": "Kein Waffenstillstand vereinbart"})
    assert "frieden" in result["kategorien"]
    assert result["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"


def test_nested_original_metadata_is_preserved_without_mutation():
    metadata = {"source_id": "feed-17", "labels": ["raw", "unreviewed"]}
    original = {"titel": "Waldschutz", "metadata": metadata}
    before = copy.deepcopy(original)
    result = classify_entry(original)
    assert original == before
    assert result["metadata"] == before["metadata"]
    assert result["metadata"] is metadata


def test_malformed_snapshot_entry_is_not_silently_dropped():
    snapshot = {
        "datenfeed": "VERFUEGBAR_READONLY",
        "kandidaten": [{"titel": "Waldschutz"}, None],
    }
    with pytest.raises(ValueError):
        classify_feed_snapshot(snapshot)


def test_unavailable_snapshot_is_copied_without_claiming_classification():
    original = {"datenfeed": "NICHT_VERFUEGBAR", "kandidaten": []}
    result = classify_feed_snapshot(original)
    assert result == original
    assert result is not original
    assert "klassifizierungs_status" not in result
    assert "klassifizierungs_statistik" not in result


def test_keyword_tags_never_change_content_review_status():
    matched = classify_entry({"titel": "Waffenstillstand vereinbart"})
    unmatched = classify_entry({"titel": "Lokale Ausstellung"})
    assert matched["klassifizierungs_status"] == "KATEGORISIERT"
    assert unmatched["klassifizierungs_status"] == "UNBEKANNT"
    assert matched["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
    assert unmatched["inhaltliche_pruefung"] == "NICHT_GEPRUEFT"
