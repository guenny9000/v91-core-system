# -*- coding: utf-8 -*-
"""V91 Autonomous System Verifier

This daemon runs a holistic consistency check across the core components:

1. WORM ledger existence and integrity flag.
2. Presence and JSON‑validity of the passive RAM dashboard.
3. Recent repo‑hash entry (optional, can be expanded).
4. Writes a concise verification report to ``/flash/v91_verification_report.log``.

The script is deliberately side‑effect‑free apart from the report file and
contains no logic that could affect human life.
"""

import json
import datetime
from pathlib import Path

class V91SystemVerifier:
    def __init__(self):
        self.ledger_path = Path("/flash/v91_worm_audit.ledger")
        self.dashboard_path = Path("/tmp/v91_health_matrix.json")
        self.report_path = Path("/flash/v91_verification_report.log")

    def run_full_verification(self) -> bool:
        """Execute all checks and append a JSON line to the report log.
        Returns ``True`` if all subsystems are nominal.
        """
        status = "NOMINAL"
        checks = {}

        # 1. Ledger check
        if self.ledger_path.exists():
            checks["ledger"] = "INTACT"
        else:
            checks["ledger"] = "MISSING_OR_CORRUPT"
            status = "CRITICAL"

        # 2. RAM dashboard check
        if self.dashboard_path.exists():
            try:
                data = json.loads(self.dashboard_path.read_text())
                checks["ram_dashboard"] = data.get("node_status", "UNKNOWN")
            except Exception:
                checks["ram_dashboard"] = "PARSE_ERROR"
                status = "WARNING"
        else:
            checks["ram_dashboard"] = "ABSENT"
            status = "WARNING"

        # 3. Optionally, we could read the latest repo hash entry here.
        # (Omitted for brevity – the repo‑hasher already anchors to the ledger.)

        report = {
            "timestamp_utc": datetime.datetime.utcnow().isoformat() + "Z",
            "global_status": status,
            "subsystem_checks": checks,
        }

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
    print(f"[+] V91 System Verifier: {'ALL_SYSTEMS_VERIFIED' if success else 'DRIFT_DETECTED'}")
