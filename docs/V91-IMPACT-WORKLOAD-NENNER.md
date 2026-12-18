# V91 Impact Workload-Nenner (protocol section 4)

Status: [DESIGN] - implemented as a tested, read-only calculation module.
CLAIM != EVIDENCE: this document and the module prove a calculation path,
never a real-world saving. WIRKUNG AUSSEN remains UNKNOWN until real
operator measurements exist (issue #101).

## Why

controller/impact.py compares two real measurement windows and reports
saved_per_sample. The V91 Resource Savings Verification Protocol
(section 4) forbids treating a per-sample difference as an impact claim
without a comparable workload/output denominator: a lower consumption may
only reflect lower production, occupancy, or service level. Issue #419
lists the missing workload denominator as the next real design step.

## What

compute_workload_normalized_impact() in controller/impact.py extends
compute_impact() (REUSE, no second impact module, NO_DUPLICATE_SYSTEMS):

- Caller supplies workload rows (same CSV row schema: timestamp, value,
  source_type) for the SAME two windows as the resource rows.
- Result reports baseline/after workload means, resource intensity per
  workload unit, saved_per_workload_unit and, if a CO2 factor is given,
  co2_change_kg_per_workload_unit.
- Fail-closed workload gates: rejected, too few, or non-positive workload
  samples produce QUARANTINE with explicit flags
  (WORKLOAD_REJECTED_ROWS, WORKLOAD_TOO_FEW_SAMPLES,
  WORKLOAD_INVALID_DENOMINATOR). No silent per-sample fallback.
  UNKNOWN != PASS.
- The status field describes the NORMALIZED claim: VALID only when the
  resource comparison is VALID and saved_per_workload_unit > 0.
- Thresholds (min_samples, dqi_min, noise_factor) stay caller parameters
  (protocol section 4); the effective thresholds are recorded per result.
- NEVER a total: totals require full window coverage and a shared system
  boundary, which this function cannot verify. Per-sample and per-unit
  differences are never summed (aggregation_status records this).

## Honest limits

- NORMALIZED != VERIFIED: a normalized VALID result is a calculation
  result, not independent review (RECHNEN != ENTSCHEIDEN).
- Workload comparability (same unit, same boundary, same operating
  conditions) is the CALLER's responsibility; the module only gates the
  arithmetic.
- Calibration status per sensor (calibration_ref, issue #419 remainder)
  remains open; kalibrierungs_bruecke.py exists for sensor calibration
  evaluation and is NOT duplicated here.

## Test

tests/test_impact_workload.py (9 tests, stdlib-only plus pytest.raises).
