"""Structured JSON audit logger for V91 core system.

All critical actions (e.g., signing, firewall decisions, emergency protection triggers)
should emit a log entry via ``audit_log(event_type, payload)``. The log format
is a single JSON object per line written to ``logs/audit.log``. The function
adds a timestamp, hostname and the calling module name automatically.
"""

import json
import logging
import os
import socket
import datetime
import inspect

# Ensure the logs directory exists
LOG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "logs"))
os.makedirs(LOG_DIR, exist_ok=True)
AUDIT_LOG_PATH = os.path.join(LOG_DIR, "audit.log")

# Configure a dedicated logger that writes raw JSON lines
_logger = logging.getLogger("v91.audit")
_logger.setLevel(logging.INFO)
_handler = logging.FileHandler(AUDIT_LOG_PATH)
_handler.setFormatter(logging.Formatter("%(message)s"))
_logger.addHandler(_handler)

def audit_log(event_type: str, payload: dict | None = None) -> None:
    """Write a structured audit record.

    Args:
        event_type: A short string describing the kind of event (e.g. ``"signer_success"``).
        payload: Optional dictionary with event‑specific data.
    """
    if payload is None:
        payload = {}
    # Gather context information
    record = {
        "timestamp": datetime.datetime.utcnow().replace(tzinfo=datetime.timezone.utc).isoformat(),
        "host": socket.gethostname(),
        "module": inspect.stack()[1].function,
        "event_type": event_type,
        "payload": payload,
    }
    # Write a single line JSON record
    _logger.info(json.dumps(record, separators=(",", ":")))
