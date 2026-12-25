# -*- coding: utf-8 -*-
"""V91 Autonomous System Verifier

Checks whether local files are present and readable. File existence is not
integrity, and a missing or unknown status is not NOMINAL.

1. Ledger path: PRESENT_UNVERIFIED or MISSING. Bytes are not hashed here.
2. Dashboard JSON: parsed status, or ABSENT / PARSE_ERROR.
3. Appends one JSON line to the report log when that path is writable.

This module does not establish WORM storage and does not control other systems.
"""

import json
import datetime
from pathlib import Path

_WORSE = {"NOMINAL": 0, "WARNING": 1, "UNVERIFIED": 2, "CRITICAL": 3}


def _worse(current: str, candidate: str) -> str:
    if _WORSE.get(candidate, 2) > _WORSE.get(current, 2):
        return candidate
    return current


class V91SystemVerifier:
    def __init__(self):
        self.ledger_path = Path("/flash/v91_worm_audit.ledger")
        self.dashboard_path = Path("/tmp/v91_health_matrix.json")
        self.report_path = Path("/flash/v91_verification_report.log")
        self.last_report = None

    def run_full_verification(self) -> bool:
        """Execute presence checks and append a JSON line to the report log.

        Returns True only when global_status is NOMINAL. Presence of a ledger
        file alone is not NOMINAL, because this verifier does not check bytes.
        """
        status = "NOMINAL"
        checks = {}

        if self.ledger_path.is_file():
            checks["ledger"] = "PRESENT_UNVERIFIED"
            status = _worse(status, "UNVERIFIED")
        else:
            checks["ledger"] = "MISSING"
            status = _worse(status, "CRITICAL")

        if self.dashboard_path.is_file():
            try:
                data = json.loads(self.dashboard_path.read_text(encoding="utf-8"))
                node_status = data.get("node_status")
                if not isinstance(node_status, str) or node_status.strip() == "" or node_status == "UNKNOWN":
                    checks["ram_dashboard"] = "UNKNOWN"
                    status = _worse(status, "UNVERIFIED")
                else:
                    checks["ram_dashboard"] = node_status
                    if node_status != "NOMINAL":
                        status = _worse(status, "WARNING")
            except Exception:
                checks["ram_dashboard"] = "PARSE_ERROR"
                status = _worse(status, "WARNING")
        else:
            checks["ram_dashboard"] = "ABSENT"
            status = _worse(status, "WARNING")

        report = {
            "timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
            "global_status": status,
            "subsystem_checks": checks,
            "limits": {
                "ledger_bytes_verified": False,
                "worm_claimed": False,
            },
        }
        self.last_report = report

        try:
            self.report_path.parent.mkdir(parents=True, exist_ok=True)
            with self.report_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(report) + "\n")
        except Exception:
            # Failure to write the report should not mask verification result.
            pass

        return status == "NOMINAL"

if __name__ == "__main__":
    verifier = V91SystemVerifier()
    success = verifier.run_full_verification()
    reported = verifier.last_report["global_status"] if verifier.last_report else "UNKNOWN"
    print(f"[+] V91 System Verifier: {reported if not success else 'ALL_SYSTEMS_VERIFIED'}")
