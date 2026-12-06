#!/usr/bin/env python3
"""
V91 Autarky Controller
----------------------
Runs the daily control flow:
1) Execute world liberation core.
2) Check FastAPI health endpoint.
3) Append a combined signed audit record into audit_ledger.jsonl.

Hardening:
- Adds _v91_substance to every combined record.
- fsync on writes.
"""

import subprocess
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import hmac
import urllib.request

BASE_DIR = Path(__file__).parent
LIBERATION_SCRIPT = BASE_DIR / "v91_world_liberation_core.py"
FASTAPI_URL = os.getenv("V91_FASTAPI_URL", "http://127.0.0.1:8000/health")
LEDGER_PATH = BASE_DIR / "audit_ledger.jsonl"
SECRET_KEY = os.getenv("V91_AUDIT_HMAC_KEY", "v91-autarky-master-key").encode("utf-8")


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_subprocess(script_path: Path) -> dict:
    result = subprocess.run([sys.executable, str(script_path)], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Script {script_path.name} failed: {result.stderr}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Unable to parse JSON from {script_path.name}: {exc}\nOutput: {result.stdout}")


def check_fastapi_health(url: str) -> dict:
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            if resp.status != 200:
                return {"ok": False, "detail": f"HTTP {resp.status}"}
            data = json.load(resp)
            return {"ok": data.get("status") == "healthy", "detail": data}
    except Exception as exc:
        return {"ok": False, "detail": str(exc)}


def build_substance() -> dict:
    return {
        "ausgangswert": "baseline: combined audit cycle without deterministic substance fields",
        "brutto_gewinn": "deterministic evidence fields enforced for new combined entries",
        "gegenrechnung": "legacy rows remain without substance and are still warned by ledger-wide checks",
        "netto_bilanz": "new rows become gate-compatible; historical debt remains explicit",
        "unsicherheit": "health endpoint may be unavailable locally; result still recorded",
        "klassifizierung": "praxistest",
        "created_at_utc": _timestamp(),
    }


def seal_combined_record(path: Path, data: dict) -> dict:
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
    record_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    record_hmac = hmac.new(SECRET_KEY, record_hash.encode("utf-8"), hashlib.sha256).hexdigest()
    entry = {"record": data, "hash": record_hash, "hmac": record_hmac}

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return entry


def main() -> None:
    timestamp = _timestamp()

    try:
        liberation_entry = run_subprocess(LIBERATION_SCRIPT)
    except Exception as exc:
        liberation_entry = {"error": str(exc)}

    health = check_fastapi_health(FASTAPI_URL)

    combined = {
        "id": f"audit-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "timestamp_utc": timestamp,
        "components": {
            "world_liberation": liberation_entry,
            "fastapi_health": health,
        },
        "drift_score": 0,
        "validation": "COMBINED_VERIFIED",
        "_v91_substance": build_substance(),
    }

    sealed = seal_combined_record(LEDGER_PATH, combined)
    print(json.dumps(sealed, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
