# V91 Measurement Core

## Status
Experimental prototype.
Read-only measurement.

## Scope
The measurement core collects real local readings
where a verified source is available.
Missing values remain UNKNOWN.
Ecological values are never estimated.

## Installation
Python 3.10 or newer.
Install:
    python -m pip install psutil pytest

## Manual measurement
    python controller/measurement_core.py \
      --ledger runtime/v91-measurements.jsonl \
      --root .

## Verify ledger
    python controller/measurement_core.py \
      --verify-only \
      --ledger runtime/v91-measurements.jsonl

## Tests
    python -m pytest tests/ -q

## Compile
    python -m py_compile controller/metrics.py controller/measurement_core.py

## Status values
- **UNKNOWN**: No verified source or no sample.
- **DATA_AVAILABLE**: A value was collected from the named source.
- **INVALID**: A value failed validation.
- **CHAIN_VALID**: The local hash chain verifies.
- **EMPTY_LEDGER**: No records exist.
- **FAILED_CLOSED**: Verification or collection could not safely complete.

## Security limitations
The JSONL ledger is hash-chained.
It is not WORM storage.
It is not digitally signed.
It does not provide trusted timestamps.
It does not prove that a sensor reading is physically accurate.
A local administrator can replace the ledger
and its hashes.

## Future work
1. Physical energy meter integration.
2. Physical water meter integration.
3. Verified emissions factors.
4. External authenticated audit anchoring.
5. Retention and recovery tests.
6. Independent sensor validation.

No automatic system actions are authorized.
