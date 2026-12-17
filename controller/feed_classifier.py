"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
Deterministic keyword tagging for V91 read-only feed candidates.

This module adds descriptive tags only. It does not verify claims, infer intent,
rank people or sources, fetch data, write files, or change the raw feed reader.
"""
from __future__ import annotations

import re
from typing import Any

RULE_VERSION = "1.1.0"

# Open, documented negation terms (Issue #839). A negation hit marks
# descriptive context only. It is NOT semantic understanding, NOT a fact
# verdict, and it never removes or downgrades a category hit.
NEGATION_TERMS: tuple[str, ...] = (
    "kein", "keine", "nicht", "gescheitert", "geplatzt",
    "abgelehnt", "ohne", "scheitert", "failed", "no",
)

# Keep categories descriptive and overlapping. A keyword hit is a search aid,
# never evidence that an event happened or that a claim is true.
KEYWORDS: dict[str, tuple[str, ...]] = {
    "frieden": (
        "frieden", "waffenstillstand", "ceasefire", "peace talks",
        "friedensgespraech", "friedensgespräch", "verhandlungen", "verhandlung",
        "negotiation", "deeskalation", "de-escalation", "diplomatie",
        "diplomacy", "konfliktloesung", "konfliktlösung",
        "conflict resolution", "abkommen", "agreement",
    ),
    "infrastruktur": (
        "energie", "energy", "solaranlage", "solarenergie", "photovoltaik",
        "windkraft", "wasserkraft", "stromnetz", "power grid", "wasserwerk",
        "water supply", "strasse", "straße", "road", "bruecke", "brücke",
        "bridge", "netzwerk", "network", "reparatur", "repair",
        "aufbau", "reconstruction", "logistik", "logistics",
        "versorgung", "infrastructure",
    ),
    "natur": (
        "klima", "climate", "umwelt", "environment", "artenvielfalt",
        "biodiversitaet", "biodiversität", "biodiversity", "wald", "forest",
        "wasser", "water", "boden", "soil", "nachhaltigkeit", "sustainability",
        "naturschutz", "waldschutz", "forest protection", "conservation",
        "regeneration", "renaturierung",
        "restoration",
    ),
    "humanitaer": (
        "hilfe", "aid", "humanitaer", "humanitär", "humanitarian",
        "notfall", "emergency", "fluechtling", "flüchtling", "refugee",
        "medizin", "medical", "nahrung", "food", "unterkunft", "shelter",
        "katastrophe", "disaster", "rettung", "rescue",
    ),
    "konflikt": (
        "krieg", "war", "angriff", "attack", "gewalt", "violence",
        "konflikt", "conflict", "angriffe", "angriffen", "kampf", "fighting", "sanktion",
        "sanction", "boykott", "boycott", "eskalation", "escalation",
    ),
}

_CATEGORY_ORDER = tuple(KEYWORDS)


def _matches(text: str, keyword: str) -> bool:
    """Match a whole word/phrase, not an accidental substring."""
    pattern = r"(?<!\w)" + re.escape(keyword.casefold()) + r"(?!\w)"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def classify_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Return a copied candidate with transparent keyword-hit metadata."""
    if not isinstance(entry, dict):
        raise ValueError("feed entry must be an object")

    title = entry.get("titel", "")
    description = entry.get("beschreibung", "")
    if not isinstance(title, str) or not isinstance(description, str):
        raise ValueError("titel and beschreibung must be strings when present")

    text = " ".join((title, description)).casefold()
    hits = {
        category: [word for word in words if _matches(text, word)]
        for category, words in KEYWORDS.items()
    }
    hits = {category: found for category, found in hits.items() if found}
    categories = [category for category in _CATEGORY_ORDER if category in hits]
    negation_hits = [term for term in NEGATION_TERMS if _matches(text, term)]

    result = dict(entry)
    result["kategorien"] = categories
    result["keyword_treffer"] = hits
    result["negationskontext"] = bool(negation_hits)
    result["negations_treffer"] = negation_hits
    result["klassifizierungs_status"] = "KATEGORISIERT" if categories else "UNBEKANNT"
    result["klassifizierungs_methode"] = "DETERMINISTISCHE_KEYWORD_REGELN"
    result["klassifizierungs_regel_version"] = RULE_VERSION
    result["inhaltliche_pruefung"] = "NICHT_GEPRUEFT"
    return result


def classify_feed_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Classify a successful read-only snapshot without mutating its input.

    Unavailable snapshots are returned unchanged. A malformed successful
    snapshot fails closed with ValueError rather than silently dropping data.
    """
    if not isinstance(snapshot, dict):
        raise ValueError("feed snapshot must be an object")
    if snapshot.get("datenfeed") != "VERFUEGBAR_READONLY":
        return dict(snapshot)

    entries = snapshot.get("kandidaten")
    if entries is None:
        # Single-feed responses use "eintraege"; monitor snapshots use
        # "kandidaten". Support both without changing the source schema.
        entries = snapshot.get("eintraege")
        target_key = "eintraege"
    else:
        target_key = "kandidaten"
    if not isinstance(entries, list):
        raise ValueError("successful feed snapshot must contain a candidate list")

    classified = [classify_entry(entry) for entry in entries]
    stats = {"gesamt": len(classified)}
    stats.update({
        category: sum(category in item["kategorien"] for item in classified)
        for category in _CATEGORY_ORDER
    })
    stats["unbekannt"] = sum(
        item["klassifizierungs_status"] == "UNBEKANNT" for item in classified
    )
    stats["negationskontext"] = sum(
        item["negationskontext"] for item in classified
    )

    result = dict(snapshot)
    result[target_key] = classified
    result["klassifizierungs_statistik"] = stats
    result["klassifizierungs_status"] = "KATEGORISIERT"
    result["inhaltliche_pruefung"] = "NICHT_GEPRUEFT"
    return result
