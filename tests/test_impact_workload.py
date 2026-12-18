#!/usr/bin/env python3
"""Tests - workload-normalized impact (protocol section 4, issue #419)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "controller"))

from impact import compute_workload_normalized_impact  # noqa: E402


def rows(values, day, source="direct_sensor"):
    return [
        {"timestamp": f"2026-11-{day:02d}T00:{i:02d}:00+00:00", "value": v, "source_type": source}
        for i, v in enumerate(values)
    ]


BASE = rows([100, 101, 99, 100, 102, 98], 1)
AFTER = rows([80, 81, 79, 80, 82, 78], 2)
WL_BASE = rows([10, 10, 10, 10, 10, 10], 1)
WL_AFTER_SAME = rows([10, 10, 10, 10, 10, 10], 2)
WL_AFTER_DROP = rows([8, 8, 8, 8, 8, 8], 2)


def test_normalized_improvement_valid():
    r = compute_workload_normalized_impact(
        "kwh", BASE, AFTER, "kWh", WL_BASE, WL_AFTER_SAME, "produced_units"
    )
    assert r["status"] == "VALID"
    assert r["workload_status"] == "COMPARABLE"
    # baseline 100/10=10, after 80/10=8 -> 2.0 kWh per produced unit saved
    assert r["saved_per_workload_unit"] == 2.0
    assert r["saved_per_sample"] == 20.0


def test_output_drop_removes_normalized_claim():
    # per-sample saving 20 exists, but output dropped from 10 to 8:
    # intensity 100/10=10 vs 80/8=10 -> no normalized improvement.
    r = compute_workload_normalized_impact(
        "kwh", BASE, AFTER, "kWh", WL_BASE, WL_AFTER_DROP, "produced_units"
    )
    assert r["status"] == "NO_IMPROVEMENT"
    assert r["saved_per_workload_unit"] == 0.0


def test_too_few_workload_samples_quarantined():
    r = compute_workload_normalized_impact(
        "kwh", BASE, AFTER, "kWh", WL_BASE[:3], WL_AFTER_SAME, "produced_units"
    )
    assert r["status"] == "QUARANTINE"
    assert "WORKLOAD_TOO_FEW_SAMPLES" in r["flags"]
    assert r["workload_status"] == "NOT_COMPUTED"
    assert "saved_per_workload_unit" not in r


def test_nonpositive_workload_quarantined():
    r = compute_workload_normalized_impact(
        "kwh", BASE, AFTER, "kWh", WL_BASE, rows([0, 10, 10, 10, 10, 10], 2), "produced_units"
    )
    assert r["status"] == "QUARANTINE"
    assert "WORKLOAD_INVALID_DENOMINATOR" in r["flags"]


def test_rejected_workload_rows_quarantined():
    bad = WL_AFTER_SAME + [{"timestamp": "x", "value": "nan", "source_type": "??"}]
    r = compute_workload_normalized_impact("kwh", BASE, AFTER, "kWh", WL_BASE, bad, "produced_units")
    assert r["status"] == "QUARANTINE"
    assert "WORKLOAD_REJECTED_ROWS" in r["flags"]
    assert r["workload_rejected_rows"] == 1


def test_resource_quarantine_propagates():
    r = compute_workload_normalized_impact(
        "kwh", BASE, rows([100, 99, 101, 100, 102, 98], 2), "kWh",
        WL_BASE, WL_AFTER_SAME, "produced_units"
    )
    assert r["status"] == "QUARANTINE"
    assert "NOT_SIGNIFICANT" in r["flags"]


def test_co2_per_workload_unit_and_thresholds_recorded():
    r = compute_workload_normalized_impact(
        "kwh", BASE, AFTER, "kWh", WL_BASE, WL_AFTER_SAME, "produced_units",
        co2_factor_kg_per_unit=0.4, co2_source="UBA",
    )
    assert r["co2_change_kg_per_workload_unit"] == 0.8
    assert r["thresholds"]["min_samples"] == 5
    assert r["co2_factor_source"] == "UBA"


def test_never_a_total_saving():
    r = compute_workload_normalized_impact(
        "kwh", BASE, AFTER, "kWh", WL_BASE, WL_AFTER_SAME, "produced_units"
    )
    for forbidden in ("saved_total", "total_saved", "co2_saved_kg_total"):
        assert forbidden not in r
    assert r["aggregation_status"] == "NOT_AGGREGATED_NO_TOTAL_WITHOUT_FULL_WINDOW_COVERAGE"


def test_empty_workload_unit_raises():
    import pytest

    with pytest.raises(ValueError):
        compute_workload_normalized_impact(
            "kwh", BASE, AFTER, "kWh", WL_BASE, WL_AFTER_SAME, "  "
        )
