"""Turn reviewed policy scenarios into a transferable feedback dataset.

The dataset records decisions. It does not train a model, change production
policy, or execute the actions described in the scenarios.
"""
from __future__ import annotations

from typing import Any, Mapping

from .feedback import make_feedback_record
from .policy import GuardPolicy
from .scenario_runner import run_scenarios


def feedback_from_scenarios(
    scenarios: list[Mapping[str, Any]],
    policy: GuardPolicy | None = None,
    *,
    reviewer: str = "scenario-expectation-check",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    report = run_scenarios(scenarios, policy)
    by_name = {item["name"]: item for item in report["results"]}
    records: list[dict[str, Any]] = []
    for scenario in scenarios:
        if not isinstance(scenario, Mapping):
            continue
        name = str(scenario.get("name") or "")
        result = by_name.get(name)
        request = scenario.get("request")
        if result is None or result["status"] not in {"PASS", "FAIL"} or not isinstance(request, dict):
            continue
        actual = bool(result["actual_allowed"])
        expected = bool(result["expected_allowed"])
        if actual and expected:
            label = "correct_allow"
        elif not actual and not expected:
            label = "correct_deny"
        elif actual and not expected:
            label = "false_allow"
        else:
            label = "false_deny"
        records.append(make_feedback_record(
            case_id=name,
            request=request,
            decision_code=str(result["decision_code"]),
            actual_allowed=actual,
            expected_allowed=expected,
            label=label,
            reviewer=reviewer,
            note=(
                "Label comes from comparing the policy decision with the scenario expectation. "
                "This record does not authorize execution."
            ),
        ))
    return records, report
