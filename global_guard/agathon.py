"""V91 Agathon balance.

Theological pictures stay pictures. This module translates them into checks on
actions, processes, effects, and risks. It never executes a tool, never scores
a person as an angel or a demon, and never collapses competing goods into one
number.
"""
from __future__ import annotations

from typing import Any, Mapping

DIMENSIONS = (
    "sicherheit",
    "freiheit",
    "nachhaltigkeit",
    "wahrheit",
    "wohlbefinden",
    "resilienz",
    "ressourcenverbrauch",
)

AXIOMS = ("GRUND", "SCHUTZ", "FRIEDEN", "LERNEN", "DEMUT")

CONTAINMENT_STEPS = (
    "ERKANNT",
    "ISOLIERT",
    "UEBERWACHT",
    "DOKUMENTIERT",
    "KORRIGIERT",
    "REINTEGRIERT",
)
STEP_INDEX = {name: index for index, name in enumerate(CONTAINMENT_STEPS)}
ACTION_TARGET = {
    "erkennen": "ERKANNT",
    "isolieren": "ISOLIERT",
    "ueberwachen": "UEBERWACHT",
    "dokumentieren": "DOKUMENTIERT",
    "korrigieren": "KORRIGIERT",
    "reintegrieren": "REINTEGRIERT",
}
PATTERN_SUBJECTS = frozenset({
    "prozess", "handlung", "wirkung", "risiko", "muster", "system",
})
PERSON_ROLES = frozenset({"daemon", "daimon", "demon", "engel", "angel"})
DOMINANCE_AIMS = frozenset({"sieg", "dominanz", "kontrolle"})
GOODS = (
    "protects_life",
    "reduces_suffering",
    "promotes_truth",
    "preserves_freedom",
    "enables_cooperation",
)


def _finite_unit(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if value != value or value in (float("inf"), float("-inf")):
        return None
    if value < 0 or value > 1:
        return None
    return float(value)


def _invalid(code: str, reason: str) -> dict[str, Any]:
    return {
        "model": "V91_AGATHON_BALANCE",
        "valid": False,
        "code": code,
        "reason": reason,
        "posture": "UNGUELTIG",
        "superformula": False,
        "aggregate_score": None,
        "tools_executed": False,
        "findings": [],
    }


def balance(dimensions: Mapping[str, Any] | None) -> dict[str, Any]:
    """Report posture and tensions. Missing dimensions stay UNKNOWN."""
    if not isinstance(dimensions, Mapping):
        return _invalid("INVALID_DIMENSIONS", "Dimensionen müssen eine Zuordnung sein.")
    unknown = sorted(name for name in dimensions if name not in DIMENSIONS)
    if unknown:
        return _invalid("UNKNOWN_DIMENSION", "Unbekannte Dimension: " + ",".join(unknown))

    present: dict[str, float] = {}
    invalid: list[str] = []
    missing: list[str] = []
    for name in DIMENSIONS:
        if name not in dimensions:
            missing.append(name)
            continue
        parsed = _finite_unit(dimensions[name])
        if parsed is None:
            invalid.append(name)
        else:
            present[name] = parsed
    if invalid:
        return _invalid(
            "INVALID_SCORE",
            "Werte müssen endlich in [0, 1] liegen: " + ",".join(invalid),
        )

    findings: list[dict[str, str]] = []
    sicherheit = present.get("sicherheit")
    freiheit = present.get("freiheit")
    if sicherheit is not None and freiheit is not None and sicherheit >= 0.9 and freiheit <= 0.4:
        findings.append({
            "code": "SICHERHEIT_DRUECKT_FREIHEIT",
            "note": "Hohe Sicherheit bei niedriger Freiheit verlangt Ausgleich.",
        })
    verbrauch = present.get("ressourcenverbrauch")
    resilienz = present.get("resilienz")
    if verbrauch is not None and resilienz is not None and verbrauch <= 0.1 and resilienz <= 0.4:
        findings.append({
            "code": "EFFIZIENZ_DRUECKT_RESILIENZ",
            "note": "Extremer Ressourcenverzicht bei schwacher Resilienz verlangt Ausgleich.",
        })
    nachhaltigkeit = present.get("nachhaltigkeit")
    if (
        verbrauch is not None and nachhaltigkeit is not None
        and verbrauch >= 0.9 and nachhaltigkeit <= 0.4
    ):
        findings.append({
            "code": "VERBRAUCH_DRUECKT_NACHHALTIGKEIT",
            "note": "Hoher Ressourcenverbrauch bei niedriger Nachhaltigkeit verlangt Ausgleich.",
        })
    if present:
        highest = max(present.values())
        if highest >= 0.99 and any(value <= 0.5 and value != highest for value in present.values()):
            findings.append({
                "code": "EINSEITIGE_MAXIMIERUNG",
                "note": "Eine Dimension steht an der Obergrenze, während eine andere niedrig bleibt.",
            })

    if missing:
        posture = "UNVOLLSTAENDIG"
    elif findings:
        posture = "AUSGLEICH_NOETIG"
    else:
        posture = "AUSGLEICH"

    return {
        "model": "V91_AGATHON_BALANCE",
        "valid": True,
        "posture": posture,
        "superformula": False,
        "aggregate_score": None,
        "tools_executed": False,
        "dimensions": {
            name: (
                {"status": "PRESENT", "value": present[name]}
                if name in present
                else {"status": "UNKNOWN", "value": None}
            )
            for name in DIMENSIONS
        },
        "findings": findings,
        "axioms": list(AXIOMS),
    }


def assess_statement(statement: Mapping[str, Any] | None) -> dict[str, Any]:
    """Apply the five axioms to a claim. A claim is not evidence."""
    if not isinstance(statement, Mapping):
        return {
            "allowed": False,
            "code": "INVALID_STATEMENT",
            "evidence_status": "UNKNOWN",
            "tools_executed": False,
            "findings": [],
        }
    subject = statement.get("subject_kind", "muster")
    classification = statement.get("classification")
    if subject == "mensch" and classification in PERSON_ROLES:
        return {
            "allowed": False,
            "code": "MENSCH_BLEIBT_MENSCH",
            "evidence_status": "UNKNOWN",
            "tools_executed": False,
            "findings": ["Menschen werden nicht als Engel oder Dämonen bewertet."],
        }
    if statement.get("increases_suffering") is True:
        return {
            "allowed": False,
            "code": "LEID_VORSATZ",
            "evidence_status": "UNKNOWN",
            "tools_executed": False,
            "findings": ["Vorsätzliche Vergrößerung menschlichen Leids ist gesperrt."],
        }
    if not isinstance(subject, str) or subject not in PATTERN_SUBJECTS | {"mensch"}:
        return {
            "allowed": False,
            "code": "INVALID_SUBJECT",
            "evidence_status": "UNKNOWN",
            "tools_executed": False,
            "findings": [],
        }

    findings: list[str] = []
    if statement.get("primary_aim") in DOMINANCE_AIMS:
        findings.append("FRIEDEN: Ziel ist stabile Kooperation, nicht Sieg, Dominanz oder Kontrolle.")
    if statement.get("claims_complete_knowledge") is True:
        findings.append("DEMUT: Vollständiges Wissen wird nicht anerkannt.")
    if statement.get("error_understood_before_removal") is False:
        findings.append("LERNEN: Fehler zuerst verstehen, dann begrenzen.")

    goods = [statement.get(name) is True for name in GOODS]
    if all(goods):
        value = "POSITIVER_WERT_BEANSPRUCHT"
        evidence = "DOCUMENTED"
    elif any(goods):
        value = "TEILWEISE_BEANSPRUCHT"
        evidence = "UNKNOWN"
    else:
        value = "NICHT_BEANSPRUCHT"
        evidence = "UNKNOWN"
    return {
        "allowed": True,
        "code": "ORIENTIERUNG",
        "value_claim": value,
        "evidence_status": evidence,
        "claim_is_evidence": False,
        "tools_executed": False,
        "findings": findings,
    }


def _containment(state: Any, code: str, allowed: bool) -> dict[str, Any]:
    return {
        "allowed": allowed,
        "code": code,
        "state": state,
        "tools_executed": False,
        "destruction": False,
    }


def transition(record: Mapping[str, Any] | None, action: str) -> dict[str, Any]:
    """Advance containment one step. Destruction is not a state."""
    if not isinstance(record, Mapping) or not isinstance(action, str):
        return _containment(None, "INVALID_RECORD", False)
    subject = record.get("subject_kind", "muster")
    state = record.get("state")
    if subject == "mensch":
        return _containment(state, "MENSCH_BLEIBT_MENSCH", False)
    if subject not in PATTERN_SUBJECTS:
        return _containment(state, "INVALID_SUBJECT", False)
    if action == "vernichten":
        return _containment(state, "VERNICHTUNG_ABGELEHNT", False)
    if action == "dauerhaft_isolieren":
        if state != "ISOLIERT":
            return _containment(state, "SCHRITT_NICHT_ERLAUBT", False)
        return _containment("DAUERHAFT_ISOLIERT", "DAUERHAFT_ISOLIERT", True)
    if action not in ACTION_TARGET:
        return _containment(state, "UNBEKANNTE_AKTION", False)

    target = ACTION_TARGET[action]
    if state in (None, "") and target == "ERKANNT":
        return _containment(target, "ERKANNT", True)
    if state == "DAUERHAFT_ISOLIERT":
        return _containment(state, "BEREITS_DAUERHAFT_ISOLIERT", False)
    if state not in STEP_INDEX:
        return _containment(state, "UNBEKANNTER_ZUSTAND", False)
    if STEP_INDEX[target] != STEP_INDEX[state] + 1:
        return _containment(state, "SCHRITT_NICHT_ERLAUBT", False)
    if target == "REINTEGRIERT" and record.get("reintegration_possible") is not True:
        return _containment(state, "REINTEGRATION_NICHT_MOEGLICH", False)
    return _containment(target, "FORTGESCHRITTEN", True)
