import json
from pathlib import Path


def _base_record(include_substance=True):
    rec = {"id": "x", "timestamp_utc": "2026-01-01T00:00:00Z"}
    if include_substance:
        rec["_v91_substance"] = {
            "ausgangswert": "10 kWh",
            "brutto_gewinn": "4 kWh",
            "gegenrechnung": "1 kWh overhead",
            "netto_bilanz": "3 kWh",
            "unsicherheit": "±0.2 kWh",
            "klassifizierung": "messwert",
        }
    return rec


def _write_json(path: Path, payload: dict):
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def test_substance_gate_validate_payload_pass(tmp_path: Path):
    p = tmp_path / "payload.json"
    _write_json(p, _base_record(include_substance=True))

    cmd = f"powershell -ExecutionPolicy Bypass -File scripts/v91_substance_gate.ps1 -Mode validate_payload -PayloadPath '{p}'"
    import subprocess

    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    assert result.returncode == 0
    assert "SUBSTANCE_GATE=PASS" in result.stdout


def test_substance_gate_validate_payload_fail_missing_field(tmp_path: Path):
    p = tmp_path / "payload_missing.json"
    payload = _base_record(include_substance=True)
    del payload["_v91_substance"]["unsicherheit"]
    _write_json(p, payload)

    cmd = f"powershell -ExecutionPolicy Bypass -File scripts/v91_substance_gate.ps1 -Mode validate_payload -PayloadPath '{p}'"
    import subprocess

    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    assert result.returncode == 1
    assert "SUBSTANCE_GATE=FAIL" in result.stdout


def test_substance_gate_validate_ledger_warn_if_rows_missing_substance(tmp_path: Path):
    ledger = tmp_path / "ledger.jsonl"
    rows = [
        json.dumps({"record": _base_record(include_substance=True)}),
        json.dumps({"record": _base_record(include_substance=False)}),
    ]
    ledger.write_text("\n".join(rows) + "\n", encoding="utf-8")

    cmd = f"powershell -ExecutionPolicy Bypass -File scripts/v91_substance_gate.ps1 -Mode validate_ledger -LedgerPath '{ledger}'"
    import subprocess

    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    assert result.returncode == 0
    assert "SUBSTANCE_GATE=WARN" in result.stdout
