""" 
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
V91 protective intervention policy: Weltenwolf + Kettenbrecher.

Pure policy module. It performs no I/O, network access, logging, messaging,
process control, hardware control, or external action. A caller may use the
returned recommendation only through separately authorized integrations.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

CATEGORIES = frozenset({
    "deception", "contradiction", "corruption_allegation",
    "violence", "war_escalation", "immediate_hazard",
    "ethical_concern", "system_integrity",
})
IMMEDIACY = frozenset({"unknown", "low", "elevated", "immediate"})
REQUIRED = frozenset({
    "event_id", "category", "summary", "observed_at",
    "evidence_refs", "immediacy",
})
OPTIONAL = frozenset({
    "confidence", "human_safety_risk", "owned_system_hazard",
    "target_is_owned", "operator_authorized", "reversible_pause_available",
    "life_critical_service",
    "contradictory_evidence", "requested_action",
})


def _is_nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _has_timezone(value: Any) -> bool:
    if not _is_nonempty_string(value):
        return False
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return dt.tzinfo is not None and dt.utcoffset() is not None


def validate_event(event: Any) -> list[str]:
    """Return validation errors; an empty list means structurally valid only."""
    errors: list[str] = []
    if not isinstance(event, dict):
        return ["event: expected object"]
    missing = REQUIRED - set(event)
    extra = set(event) - REQUIRED - OPTIONAL
    if missing:
        errors.append(f"missing fields: {sorted(missing)}")
    if extra:
        errors.append(f"unknown fields: {sorted(extra)}")
    for field in ("event_id", "summary"):
        if field in event and not _is_nonempty_string(event[field]):
            errors.append(f"{field}: non-empty string required")
    if "category" in event and (not isinstance(event["category"], str) or event["category"] not in CATEGORIES):
        errors.append("category: unsupported value")
    if "immediacy" in event and (not isinstance(event["immediacy"], str) or event["immediacy"] not in IMMEDIACY):
        errors.append("immediacy: unsupported value")
    if "observed_at" in event and not _has_timezone(event["observed_at"]):
        errors.append("observed_at: ISO-8601 timestamp with timezone required")
    if "evidence_refs" in event:
        refs = event["evidence_refs"]
        if not isinstance(refs, list) or any(not _is_nonempty_string(x) for x in refs):
            errors.append("evidence_refs: expected list of non-empty references")
    if "confidence" in event:
        value = event["confidence"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            errors.append("confidence: expected number between 0 and 1")
    for field in (
        "human_safety_risk", "owned_system_hazard", "target_is_owned",
        "operator_authorized", "reversible_pause_available", "life_critical_service",
    ):
        if field in event and not isinstance(event[field], bool):
            errors.append(f"{field}: expected boolean")
    if "contradictory_evidence" in event and not isinstance(event["contradictory_evidence"], list):
        errors.append("contradictory_evidence: expected list")
    if "requested_action" in event and not _is_nonempty_string(event["requested_action"]):
        errors.append("requested_action: expected non-empty string")
    return errors


def assess_event(event: dict[str, Any]) -> dict[str, Any]:
    """Return a conservative, non-executing recommendation.

    Weltenwolf classifies evidence quality and threat context.
    Kettenbrecher recommends only a reversible pause of the caller's own
    automation when ownership, authorization, and rollback are explicit.
    """
    errors = validate_event(event)
    if errors:
        return {
            "valid": False,
            "errors": errors,
            "weltenwolf": "UNVERIFIED_INPUT",
            "kettenbrecher": "NO_ACTION",
            "recommended_action": "REQUEST_CORRECTION_OR_HUMAN_REVIEW",
            "requires_human_review": True,
        }

    category = event["category"]
    immediacy = event["immediacy"]
    refs = event["evidence_refs"]
    contradictions = event.get("contradictory_evidence", [])
    confidence = event.get("confidence")

    if category in {"deception", "contradiction", "corruption_allegation"}:
        if not refs or contradictions or (confidence is not None and confidence < 0.8):
            wolf = "UNVERIFIED_OR_CONTESTED_CLAIM"
        else:
            wolf = "EVIDENCE_REQUIRES_INDEPENDENT_REVIEW"
    elif category in {"violence", "war_escalation"}:
        wolf = "VIOLENCE_OR_ESCALATION_SIGNAL"
    elif category == "ethical_concern":
        wolf = "ETHICAL_REVIEW_ONLY"
    else:
        wolf = "SYSTEM_OR_SAFETY_SIGNAL"

    if event.get("human_safety_risk") is True and immediacy == "immediate":
        return {
            "valid": True, "errors": [], "weltenwolf": wolf,
            "kettenbrecher": "EMERGENCY_ESCALATION",
            "recommended_action": "ALERT_RESPONSIBLE_HUMAN_AND_CONTACT_LOCAL_EMERGENCY_SERVICES",
            "requires_human_review": True,
            "note": "This module does not contact services or perform physical intervention.",
        }

    if category == "ethical_concern":
        return {
            "valid": True, "errors": [], "weltenwolf": wolf,
            "kettenbrecher": "NO_ENFORCEMENT",
            "recommended_action": "ETHICAL_REFLECTION_OR_VOLUNTARY_REVIEW",
            "requires_human_review": True,
            "note": "Moral or religious disagreement is not proof of a crime or an emergency.",
        }

    can_pause_owned = all((
        event.get("owned_system_hazard") is True,
        event.get("target_is_owned") is True,
        event.get("operator_authorized") is True,
        event.get("reversible_pause_available") is True,
        event.get("life_critical_service") is False,
    ))
    if can_pause_owned and immediacy in {"elevated", "immediate"}:
        return {
            "valid": True, "errors": [], "weltenwolf": wolf,
            "kettenbrecher": "REVERSIBLE_OWNED_SYSTEM_PAUSE_RECOMMENDED",
            "recommended_action": "PAUSE_ONLY_THE_AUTHORIZED_OWNED_AUTOMATION",
            "requires_human_review": True,
            "resume_rule": "Human review and explicit re-authorization required before resuming.",
            "note": "Recommendation only; this function does not stop a process.",
        }

    if immediacy == "immediate" or category in {"violence", "war_escalation"}:
        action = "URGENT_HUMAN_REVIEW_AND_LAWFUL_ESCALATION"
    elif not refs:
        action = "GATHER_INDEPENDENT_EVIDENCE"
    else:
        action = "MONITOR_AND_REVIEW"

    return {
        "valid": True, "errors": [], "weltenwolf": wolf,
        "kettenbrecher": "HOLD_FOR_HUMAN_DECISION",
        "recommended_action": action,
        "requires_human_review": True,
        "note": "No accusation, punishment, external action, or physical intervention is authorized.",
    }
