# V91 Runbook: Deterministic Substance-Gated Ledger Flow

This runbook keeps the local V91 stack deterministic, auditable, and fail-closed.

## Scope
- Local-only operator flow.
- No external destructive actions.
- Evidence-first: CLAIM != EVIDENCE.

## Files
- Monitor: `scripts/maxbest_monitor_run.ps1`
- Verifier: `scripts/v91_uapo_verify.ps1`
- Substance gate: `scripts/v91_substance_gate.ps1`
- Safe append wrapper: `scripts/v91_append_with_gate.ps1`

## Standard Flow

1) Create payload JSON with mandatory `_v91_substance` fields.

2) Validate payload through gate and append only on PASS:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/v91_append_with_gate.ps1 `
  -LedgerPath .\audit_ledger.jsonl `
  -PayloadPath .\tmp\payload.json
```

Expected:
- `APPEND_WITH_GATE=PASS ...` or
- `APPEND_WITH_GATE=DUPLICATE_SKIPPED ...`

Fail-closed:
- `APPEND_WITH_GATE=FAIL ...` and non-zero exit.

3) Verify chain/integrity format:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/v91_uapo_verify.ps1 -LedgerPath .\audit_ledger.jsonl
powershell -ExecutionPolicy Bypass -File scripts/v91_uapo_verify.ps1 -LedgerPath .\v91_liberation_audit.jsonl
powershell -ExecutionPolicy Bypass -File scripts/v91_uapo_verify.ps1 -LedgerPath .\v91_sector_ledger.jsonl
```

4) Run monitor report:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/maxbest_monitor_run.ps1 -Root "C:\Users\AN.DER.ARBEIT\Downloads\v91_system"
```

Outputs:
- `reports/maxbest_monitor_latest.json`
- `reports/maxbest_monitor_latest.txt`

## Notes on Historical Debt
Old rows may miss `_v91_substance` and will appear as WARN in ledger-wide checks.
Do not silently rewrite history. If backfill is needed, do it explicitly with provenance.

## Operator Policy
- No merge claim without artifacts.
- No PASS claim without tool output.
- Keep local logs and report files as evidence.
