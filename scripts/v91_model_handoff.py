#!/usr/bin/env python3
"""V91 manual/model handoff adapter.

Accepts a small JSON handoff from any model or a human. No model API,
shared agent framework, network, GPU, Ollama, or common "grid" is required.
It reuses the canonical Evidence Exchange implementation; it does not
create a second evidence format or execute submitted code.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from controller.evidence_report import (  # noqa: E402
    EvidenceReportError,
    VALID_STATUSES,
    build_report,
    load_report,
    save_report,
    verify_report,
)

TOP_LEVEL_KEYS = {
    "schema_version", "producer", "subject", "environment", "tools",
    "findings", "risks", "suggested_improvement", "tests",
    "required_authorization", "rollback", "not_verified",
}
ENVIRONMENTS = {"ONLINE", "OFFLINE", "LOCAL", "UNKNOWN"}
FINDING_KEYS = {"claim", "status", "evidence", "note"}
TEXT_LIST_FIELDS = {"tools", "risks", "tests", "not_verified"}


class HandoffError(ValueError):
    """Invalid manual/model handoff; invalid input is never silently repaired."""


def _text(value: Any, field: str, *, optional: bool = False) -> str | None:
    if optional and value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise HandoffError(f"{field} must be non-empty text")
    return value.strip()


def validate_contribution(data: Any) -> dict:
    """Validate the portable handoff shape without assuming model identity."""
    if not isinstance(data, dict):
        raise HandoffError("handoff must be a JSON object")
    extra = set(data) - TOP_LEVEL_KEYS
    missing = TOP_LEVEL_KEYS - set(data)
    if extra or missing:
        raise HandoffError(f"fields mismatch: missing={sorted(missing)}, unknown={sorted(extra)}")
    if data["schema_version"] != 1:
        raise HandoffError("schema_version must be 1")
    producer = _text(data["producer"], "producer")
    subject = _text(data["subject"], "subject")
    environment = data["environment"]
    if not isinstance(environment, str) or environment not in ENVIRONMENTS:
        raise HandoffError(f"environment must be one of {sorted(ENVIRONMENTS)}")

    normalized: dict[str, Any] = {
        "schema_version": 1,
        "producer": producer,
        "subject": subject,
        "environment": environment,
    }
    for field in TEXT_LIST_FIELDS:
        value = data[field]
        if not isinstance(value, list) or any(not isinstance(x, str) or not x.strip() for x in value):
            raise HandoffError(f"{field} must be a list of non-empty strings")
        normalized[field] = [x.strip() for x in value]
    for field in ("suggested_improvement", "required_authorization", "rollback"):
        value = data[field]
        normalized[field] = _text(value, field, optional=True)

    findings = data["findings"]
    if not isinstance(findings, list) or not findings:
        raise HandoffError("findings must be a non-empty list")
    normalized_findings = []
    for index, finding in enumerate(findings):
        if not isinstance(finding, dict):
            raise HandoffError(f"findings[{index}] must be an object")
        extra_finding = set(finding) - FINDING_KEYS
        if extra_finding:
            raise HandoffError(f"findings[{index}] has unknown fields: {sorted(extra_finding)}")
        claim = _text(finding.get("claim"), f"findings[{index}].claim")
        status = finding.get("status")
        if not isinstance(status, str) or status not in VALID_STATUSES:
            raise HandoffError(f"findings[{index}].status is not a canonical Evidence Exchange status")
        item: dict[str, Any] = {"claim": claim, "status": status}
        if "evidence" in finding:
            item["evidence"] = finding["evidence"]
        if "note" in finding:
            item["note"] = _text(finding["note"], f"findings[{index}].note")
        normalized_findings.append(item)
    normalized["findings"] = normalized_findings
    return normalized


def build_handoff_report(data: Any) -> dict:
    """Convert a portable handoff to the existing canonical Evidence Exchange report."""
    contribution = validate_contribution(data)
    context = {
        "environment": contribution["environment"],
        "tools": contribution["tools"],
        "risks": contribution["risks"],
        "suggested_improvement": contribution["suggested_improvement"],
        "tests": contribution["tests"],
        "required_authorization": contribution["required_authorization"],
        "rollback": contribution["rollback"],
        "not_verified": contribution["not_verified"],
    }
    items = []
    for finding in contribution["findings"]:
        item = {key: value for key, value in finding.items() if key != "note"}
        note_parts = []
        if finding.get("note"):
            note_parts.append(finding["note"])
        note_parts.append("Handoff context: " + json.dumps(
            context, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ))
        item["note"] = " | ".join(note_parts)
        items.append(item)
    return build_report(
        producer=contribution["producer"],
        subject=contribution["subject"],
        items=items,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="V91 portable handoff: manual, offline, local, or API-originated model contribution"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build", help="validate handoff JSON and create canonical Evidence Exchange report")
    build.add_argument("--input", required=True)
    build.add_argument("--out", required=True)
    verify = sub.add_parser("verify", help="verify a canonical Evidence Exchange report")
    verify.add_argument("--file", required=True)
    args = parser.parse_args(argv)

    try:
        if args.command == "build":
            data = json.loads(Path(args.input).read_text(encoding="utf-8"))
            report = build_handoff_report(data)
            save_report(report, args.out)
            print(json.dumps({
                "status": "CREATED",
                "report_id": report["report_id"],
                "checksum": report["checksum"],
                "output": str(Path(args.out)),
            }, ensure_ascii=False))
            return 0
        ok, reason = verify_report(load_report(args.file))
        print(json.dumps({"verified": ok, "reason": reason}, ensure_ascii=False))
        return 0 if ok else 1
    except (OSError, json.JSONDecodeError, HandoffError, EvidenceReportError) as exc:
        print(json.dumps({"status": "REJECTED", "reason": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
