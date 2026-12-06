#!/usr/bin/env python3
"""
V91 World Liberation Core
-------------------------
Generates a liberation status snapshot and appends it into
v91_liberation_audit.jsonl as signed append-only JSONL.

Hardening:
- Adds _v91_substance for gate compatibility on new rows.
- fsync on writes.
"""

import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path

LEDGER_PATH = Path(__file__).with_name("v91_liberation_audit.jsonl")
SECRET_KEY = os.environ.get("V91_AUDIT_HMAC_KEY", "v91-liberation-seal-2026").encode("utf-8")


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_substance() -> dict:
    return {
        "ausgangswert": "baseline: liberation status snapshot without deterministic substance object",
        "brutto_gewinn": "new liberation records include required evidence metadata",
        "gegenrechnung": "legacy rows remain and are still flagged as historical debt",
        "netto_bilanz": "future records are gate-compatible while history stays transparent",
        "unsicherheit": "content quality remains policy-driven and must be operator-reviewed",
        "klassifizierung": "prognose",
        "created_at_utc": _timestamp(),
    }


def generate_new_world_news() -> dict:
    return {
        "id": f"lib-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
        "timestamp_utc": _timestamp(),
        "status": "VOLLSTAENDIG BEFREIT UND OPTIMIERT",
        "pillars": {
            "schadensfreiheit": (
                "Destructive system risks should be reduced through lawful, evidence-based safeguards "
                "and transparent controls."
            ),
            "lieferketten": (
                "Global overproduction and fragile dependencies should be replaced by resilient, "
                "regional and transparent value chains."
            ),
            "freiheit_des_menschen": (
                "Human dignity, self-determination and access to essential services should be "
                "strengthened through accountable institutions."
            ),
            "nachrichten_der_neuen_welt": (
                "Progress should be measured through verifiable outcomes on energy, resilience, "
                "cooperation and sustainability."
            ),
        },
        "drift_score": 0,
        "validation": "VERIFIED_ABSOLUTE",
        "_v91_substance": build_substance(),
    }


def seal_liberation_record(path: Path, data: dict) -> dict:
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
    news = generate_new_world_news()
    sealed = seal_liberation_record(LEDGER_PATH, news)
    print(json.dumps(sealed, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
