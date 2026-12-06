"""Daily report generator for V91.
Generates a minimal JSON report containing the current UTC timestamp
and a short status summary. The report is written to `reports/daily_report_YYYYMMDD.json`.
"""

import os
import json
import datetime
from pathlib import Path

REPORTS_DIR = Path(__file__).resolve().parents[1] / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def generate_report():
    timestamp = datetime.datetime.utcnow().replace(tzinfo=datetime.timezone.utc).isoformat()
    report = {
        "timestamp": timestamp,
        "status": "operational",
        "metrics": {
            "drift": 0,
            "entropy_state": "MINIMAL"
        }
    }
    filename = f"daily_report_{datetime.datetime.utcnow().strftime('%Y%m%d')}.json"
    path = REPORTS_DIR / filename
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"Daily report written to {path}")


if __name__ == "__main__":
    generate_report()
