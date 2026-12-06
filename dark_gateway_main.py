#!/usr/bin/env python3
"""
Deterministisches Dark Processing Gateway – V91 Version 2.4.1

Dieses FastAPI‑Modul stellt einen asynchronen REST‑Endpunkt bereit, der Anträge
nach streng deterministischen Regeln prüft, kryptografisch mit HMAC‑SHA256
absichert und unveränderlich in ein WORM‑Ledger (JSON‑Lines) schreibt.

Features
--------
* **Pydantic‑Validierung** inkl. Regex‑Check für ``citizen_id`` (HE‑XXXXXX).
* **Umgebungs‑Variablen** für den Master‑Key und das Ledger‑File (Default‑Fallbacks).
* **Deterministische Entscheidungs‑Engine** – keine Ermessensspielräume.
* **Asynchrones Append‑Only‑Logging** mittels ``asyncio.to_thread`` – kein
  Blocking‑I/O im FastAPI‑Event‑Loop.
* **HMAC‑Signatur** jeder Transaktion für tamper‑evident Auditing.
"""

import os
import json
import hmac
import hashlib
import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, Tuple

from fastapi import FastAPI, status, HTTPException
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Configuration – can be overridden via environment variables for production
# ---------------------------------------------------------------------------
SECRET_KEY = os.getenv(
    "V91_MASTER_KEY", "v91-secure-audit-master-key"
).encode("utf-8")
AUDIT_LOG_PATH = os.getenv("V91_AUDIT_LOG_PATH", "audit_ledger.jsonl")

# ---------------------------------------------------------------------------
# FastAPI application definition
# ---------------------------------------------------------------------------
app = FastAPI(
    title="V91 Deterministisches Dunkelverarbeitungs‑Gateway",
    version="2.4.1",
    description=(
        "Asynchrone Engine mit Regex‑Validierung, Env‑Key und WORM‑Ledger‑"
        "Protokollierung."
    ),
)

# ---------------------------------------------------------------------------
# Request model – citizen_id must match the regional pattern "HE-XXXXXX"
# ---------------------------------------------------------------------------
class ApplicationPayload(BaseModel):
    citizen_id: str = Field(
        ..., pattern=r"^HE-\d{6}$", description="Eindeutige Kennung im Format HE-XXXXXX"
    )
    application_type: str = Field(..., description="Kategorie des Antrags")
    income: float = Field(..., ge=0, description="Nettoeinkommen in EUR")
    residence: str = Field(..., description="Wohnort / Region")

# ---------------------------------------------------------------------------
# Deterministic rule engine
# ---------------------------------------------------------------------------
class DeterministicDarkEngine:
    def __init__(self, secret_key: bytes, log_path: str):
        self.secret_key = secret_key
        self.log_path = log_path

    def evaluate_rules(self, payload: Dict[str, Any]) -> Tuple[bool, str]:
        """Deterministische Entscheidungsmatrix ohne Ermessensspielraum.

        Returns a tuple ``(passed, reason)``.
        """
        if payload.get("residence") != "Hessen":
            return False, "Außerhalb des regionalen Zuständigkeitsbereichs"
        if payload.get("income", 0) > 45_000:
            return (
                False,
                "Einkommensgrenze für automatische Dunkelverarbeitung überschritten",
            )
        return True, "Alle Kriterien erfolgreich erfüllt"

    def compute_hmac(self, record: Dict[str, Any]) -> str:
        """Create an HMAC‑SHA256 signature for the given record."""
        record_str = json.dumps(record, sort_keys=True)
        return hmac.new(self.secret_key, record_str.encode("utf-8"), hashlib.sha256).hexdigest()

    async def commit_to_worm_ledger(self, record: Dict[str, Any]) -> None:
        """Append a JSON‑line to the immutable ledger file without blocking.

        The heavy I/O work is delegated to a thread via ``asyncio.to_thread``.
        """
        def _append_sync():
            # Ensure the directory exists (audit_ledger.jsonl may be placed in a sub‑dir)
            os.makedirs(os.path.dirname(os.path.abspath(self.log_path)), exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")

        await asyncio.to_thread(_append_sync)

# Engine instance – ready for the FastAPI endpoint
engine = DeterministicDarkEngine(secret_key=SECRET_KEY, log_path=AUDIT_LOG_PATH)

# ---------------------------------------------------------------------------
# REST endpoint
# ---------------------------------------------------------------------------
@app.post("/api/v1/applications/process", status_code=status.HTTP_200_OK)
async def process_application_endpoint(payload: ApplicationPayload):
    """Process a single application.

    The flow is:
    1. Validate input via Pydantic (including regex for ``citizen_id``).
    2. Run deterministic rule evaluation.
    3. Build an audit record, sign it with HMAC, and persist it.
    4. Return a success payload.
    """
    timestamp = datetime.now(timezone.utc).isoformat()
    data = payload.model_dump()

    # 1. Deterministische Regelprüfung
    passed, reason = engine.evaluate_rules(data)
    app_status = "DARK_APPROVED" if passed else "MANUAL_FALLBACK"

    # 2. Assemble audit record
    record = {
        "timestamp": timestamp,
        "citizen_id": data["citizen_id"],
        "application_type": data["application_type"],
        "status": app_status,
        "reason": reason,
    }

    # 3. Cryptographic HMAC signature
    record["hmac_signature"] = engine.compute_hmac(record)

    # 4. Asynchronous append‑only write
    await engine.commit_to_worm_ledger(record)

    # 5. Return API response
    return {
        "success": True,
        "gateway_version": "2.4.1",
        "audit_record": record,
    }

# ---------------------------------------------------------------------------
# Development helper – run with ``uvicorn dark_gateway_main:app --reload``
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("dark_gateway_main:app", host="127.0.0.1", port=8000, reload=True)
