"""AGATHON dimension assessment for proposed changes.

This module compares declared before/after values on a shared 0..100 scale.
It does not calculate the weighted MAX-BEST function, authorize actions, or
quarantine/stop processes. Inputs are declarations, not independently verified
measurements.
"""
from __future__ import annotations

import json
import math
from collections.abc import Mapping
from pathlib import Path
from typing import Any

BENEFIT_DIMENSIONS = ("L", "N", "W", "F", "R")
COST_DIMENSIONS = ("S", "V", "K")
DIMENSIONS = BENEFIT_DIMENSIONS + COST_DIMENSIONS
LABELS = {
    "L": "life_protection",
    "N": "nature",
    "W": "wellbeing_basic_provision",
    "F": "freedom_peace",
    "R": "resource_efficiency",
    "S": "harm",
    "V": "waste",
    "K": "unnecessary_complexity",
}


def _valid_values(value: Any) -> bool:
    return (
        isinstance(value, Mapping)
        and set(value) == set(DIMENSIONS)
        and all(
            isinstance(value[key], (int, float))
            and not isinstance(value[key], bool)
            and math.isfinite(value[key])
            and 0 <= value[key] <= 100
            for key in DIMENSIONS
        )
    )


def assess_dimensions(record: Mapping[str, Any]) -> dict[str, Any]:
    """Compare declared values; incomplete or malformed input remains UNKNOWN."""
    if not isinstance(record, Mapping):
        return {"status": "UNKNOWN", "reason": "INPUT_NOT_OBJECT",
                "evidence_status": "DECLARED_INPUTS_NOT_INDEPENDENTLY_VERIFIED"}
    before = record.get("before")
    after = record.get("after")
    if not _valid_values(before) or not _valid_values(after):
        return {"status": "UNKNOWN", "reason": "MISSING_OR_INVALID_DIMENSIONS",
                "required_dimensions": list(DIMENSIONS),
                "evidence_status": "DECLARED_INPUTS_NOT_INDEPENDENTLY_VERIFIED"}
    if not isinstance(record.get("scope"), str) or not record["scope"].strip():
        return {"status": "UNKNOWN", "reason": "MISSING_SCOPE",
                "evidence_status": "DECLARED_INPUTS_NOT_INDEPENDENTLY_VERIFIED"}
    if not isinstance(record.get("baseline_ref"), str) or not record["baseline_ref"].strip():
        return {"status": "UNKNOWN", "reason": "MISSING_BASELINE_REFERENCE",
                "evidence_status": "DECLARED_INPUTS_NOT_INDEPENDENTLY_VERIFIED"}
    if not isinstance(record.get("proposal_ref"), str) or not record["proposal_ref"].strip():
        return {"status": "UNKNOWN", "reason": "MISSING_PROPOSAL_REFERENCE",
                "evidence_status": "DECLARED_INPUTS_NOT_INDEPENDENTLY_VERIFIED"}

    deltas = {key: round(float(after[key]) - float(before[key]), 6) for key in DIMENSIONS}
    life_or_provision_regression = [key for key in ("L", "W") if deltas[key] < 0]
    other_regressions = [
        key for key in DIMENSIONS
        if key not in ("L", "W")
        and ((key in BENEFIT_DIMENSIONS and deltas[key] < 0)
             or (key in COST_DIMENSIONS and deltas[key] > 0))
    ]
    improvements = [
        key for key in DIMENSIONS
        if (key in BENEFIT_DIMENSIONS and deltas[key] > 0)
        or (key in COST_DIMENSIONS and deltas[key] < 0)
    ]

    if life_or_provision_regression:
        status = "HARD_BLOCK_REVIEW_REQUIRED"
    elif other_regressions:
        status = "REVIEW_REQUIRED"
    elif improvements:
        status = "BALANCE_CANDIDATE_NO_DEGRADATION_DETECTED"
    else:
        status = "NO_CHANGE_DETECTED"

    return {
        "schema_version": "1.0",
        "component": "V91_AGATHON_DIMENSION_ASSESSMENT",
        "status": status,
        "scope": record["scope"],
        "baseline_ref": record["baseline_ref"],
        "proposal_ref": record["proposal_ref"],
        "scale": "DECLARED_0_TO_100",
        "deltas": deltas,
        "improved_dimensions": improvements,
        "regressed_dimensions": life_or_provision_regression + other_regressions,
        "hard_guard_regressions": life_or_provision_regression,
        "execution_mode": "ASSESSMENT_ONLY_NO_ACTION_AUTHORIZED_OR_EXECUTED",
        "evidence_status": "DECLARED_INPUTS_NOT_INDEPENDENTLY_VERIFIED",
        "limitations": [
            "No weighted MAX-BEST score is calculated; the canonical calculator remains authoritative.",
            "Values must use the same meaningful scale and comparable scope/time window.",
            "This assessment does not prove real-world impact or authorize quarantine, shutdown, or deployment.",
        ],
    }


def load_record(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError("Input must be one JSON object.")
    return value


def write_report(report: Mapping[str, Any], path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
