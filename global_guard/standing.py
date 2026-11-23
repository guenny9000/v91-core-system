"""
V91-SYSTEM-HEADER (AGATHON-SEALED v2.4)
---------------------------------------------------------------------
STATUS: ACTIVE | VERIFICATION: REQUIRED (CLAIM != EVIDENCE)
AXIOM: Schöpfung dient dem Erhalt, der Regeneration und der Zukunft.
---------------------------------------------------------------------
"""
# Standing Max-Best posture: proactive, fail-closed, and always the default.
# A review records a decision. It does not execute tools or certify a measurement.

from __future__ import annotations

from typing import Any, Mapping

from .policy import GuardPolicy, authorize_action

MODE = "MAX_BEST_PROACTIVE"
EVIDENCE_FIELDS = (
    ("baseline", "baseline"),
    ("zeitraum", "period"),
    ("methode", "method"),
    ("quelle", "source"),
)


def standing_policy() -> GuardPolicy:
    """Return the always-on limits: local read and analysis, no network, no mutation."""
    return GuardPolicy()


def _field_present(evidence: Mapping[str, Any], *names: str) -> bool:
    for name in names:
        value = evidence.get(name)
        if isinstance(value, str) and value.strip():
            return True
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return True
    return False


def evidence_status(request: Mapping[str, Any] | None) -> str:
    """Self-reported fields can reach DOCUMENTED. They never count as VERIFIED."""
    if not isinstance(request, Mapping):
        return "UNKNOWN"
    evidence = request.get("evidence")
    if not isinstance(evidence, Mapping):
        return "UNKNOWN"
    if all(_field_present(evidence, primary, alias) for primary, alias in EVIDENCE_FIELDS):
        return "DOCUMENTED"
    return "UNKNOWN"


def review(request: Mapping[str, Any], policy: GuardPolicy | None = None, *, human_approved: bool = False) -> dict[str, Any]:
    """Proactively decide before any effect. Unknown and prohibited requests fail closed."""
    active = policy or standing_policy()
    decision = authorize_action(request, active, human_approved=human_approved)
    status = evidence_status(request if isinstance(request, Mapping) else None)
    return {
        "mode": MODE,
        "always_on": True,
        "tools_executed": False,
        "policy_change_applied": False,
        "claim_is_evidence": False,
        "evidence_status": status,
        "decision": decision.to_dict(),
        "proactive_findings": [
            "Entscheidung liegt vor der Wirkung.",
            "Fehlende Baseline, Zeitraum, Methode oder Quelle bleibt UNKNOWN.",
            "DOCUMENTED ist eine vollständige Selbstangabe, kein unabhängiger Nachweis.",
        ],
    }
