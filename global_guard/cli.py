"""Command-line interface for isolated Global Guard evaluation."""
from __future__ import annotations

import argparse
import json

from .feedback import append_feedback, summarize_feedback
from .learning_export import feedback_from_scenarios
from .scenario_runner import load_scenarios, run_scenarios, write_report
from .agathon import assess_statement, balance as agathon_balance
from .standing import review


def main() -> int:
    parser = argparse.ArgumentParser(description="V91 Global Guard isolated evaluation")
    sub = parser.add_subparsers(dest="command", required=True)

    evaluate = sub.add_parser("evaluate", help="Run policy scenarios and write JSON report")
    evaluate.add_argument("--input", required=True, help="JSONL scenario file")
    evaluate.add_argument("--output", required=True, help="Output JSON report")

    feedback = sub.add_parser("feedback-summary", help="Summarize reviewed JSONL feedback")
    feedback.add_argument("--input", required=True, help="Feedback JSONL file")
    feedback.add_argument("--output", required=True, help="Output JSON summary")

    export = sub.add_parser(
        "export-learning",
        help="Write a feedback dataset from scenario expectations. Does not train a model.",
    )
    export.add_argument("--input", required=True, help="JSONL scenario file")
    export.add_argument("--feedback", required=True, help="Output feedback JSONL")
    export.add_argument("--report", required=True, help="Output evaluation JSON report")

    standing = sub.add_parser(
        "standing-review",
        help="Apply the always-on Max-Best proactive review. Executes nothing.",
    )
    standing.add_argument("--input", required=True, help="One JSON request object")
    standing.add_argument("--output", required=True, help="Output review JSON")

    balance_cmd = sub.add_parser(
        "balance",
        help="Evaluate the Agathon dimension balance. Executes nothing.",
    )
    balance_cmd.add_argument("--input", required=True, help="JSON object with dimensions")
    balance_cmd.add_argument("--output", required=True, help="Output balance JSON")

    args = parser.parse_args()
    if args.command == "evaluate":
        report = run_scenarios(load_scenarios(args.input))
        write_report(report, args.output)
        print(json.dumps(report["summary"], ensure_ascii=False))
        return 0 if report["status"] == "PASS" else 1

    if args.command == "export-learning":
        records, report = feedback_from_scenarios(load_scenarios(args.input))
        write_report(report, args.report)
        feedback_path = args.feedback
        from pathlib import Path
        destination = Path(feedback_path)
        if destination.exists():
            destination.unlink()
        for record in records:
            append_feedback(destination, record)
        summary = summarize_feedback(destination)
        print(json.dumps({"evaluation": report["summary"], "feedback": summary}, ensure_ascii=False))
        return 0 if report["status"] == "PASS" else 1

    if args.command == "standing-review":
        with open(args.input, encoding="utf-8") as stream:
            request = json.load(stream)
        result = review(request)
        write_report(result, args.output)
        print(json.dumps({
            "mode": result["mode"],
            "allowed": result["decision"]["allowed"],
            "code": result["decision"]["code"],
            "evidence_status": result["evidence_status"],
            "tools_executed": result["tools_executed"],
        }, ensure_ascii=False))
        return 0 if result["decision"]["allowed"] else 1

    if args.command == "balance":
        with open(args.input, encoding="utf-8") as stream:
            payload = json.load(stream)
        if not isinstance(payload, dict):
            print(json.dumps({"valid": False, "code": "INVALID_PAYLOAD"}))
            return 1
        result = {
            "balance": agathon_balance(payload.get("dimensions")),
            "statement": assess_statement(payload["statement"]) if "statement" in payload else None,
            "tools_executed": False,
        }
        write_report(result, args.output)
        statement_ok = result["statement"] is None or result["statement"]["allowed"]
        print(json.dumps({
            "posture": result["balance"].get("posture"),
            "valid": result["balance"].get("valid"),
            "statement_allowed": statement_ok,
            "tools_executed": False,
        }, ensure_ascii=False))
        return 0 if result["balance"].get("valid") and statement_ok else 1

    report = summarize_feedback(args.input)
    with open(args.output, "w", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
