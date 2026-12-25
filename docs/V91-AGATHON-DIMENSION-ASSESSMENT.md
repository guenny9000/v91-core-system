# AGATHON dimension assessment in Global Guard

This additive CLI component compares declared before/after values for the eight
dimensions named by the canonical AGATHON manifest:

- Benefits: L (life protection), N (nature), W (wellbeing/basic provision),
  F (freedom/peace), R (resource efficiency).
- Costs: S (harm), V (waste), K (unnecessary complexity).

Input values must be comparable values on the same declared 0..100 scale.
The evaluator does not assign weights and does not calculate the canonical
MAX-BEST function. The canonical calculator remains
`controller/max_best_rechner.py`.

## Run

```sh
python -m global_guard.cli agathon-assess --input input.json --output report.json
```

Required JSON fields: `scope`, `baseline_ref`, `proposal_ref`, and complete
`before` and `after` objects containing exactly L, N, W, F, R, S, V, K.

## Status meaning

- `UNKNOWN`: incomplete, malformed, or unreferenced input.
- `HARD_BLOCK_REVIEW_REQUIRED`: declared L or W regression.
- `REVIEW_REQUIRED`: another declared dimension regresses.
- `BALANCE_CANDIDATE_NO_DEGRADATION_DETECTED`: at least one declared improvement and no declared regression.
- `NO_CHANGE_DETECTED`: no declared change.

Every report states that inputs are declarations, not independently verified
measurements. The tool does not authorize or perform any action.

## Quarantine boundary

This CLI does not inspect hosts, enumerate processes, stop services, isolate
daemons, modify systemd, or alter network controls. Quarantine requires a
separate host-specific inventory, explicit allowlist, critical-service
dependency checks, recovery plan, and tested operator-controlled execution.
