#!/usr/bin/env python3
"""
V91 Universal Agent & Participant Onboarding (UAPO)
- Local participant state
- Append-only signed ledger entries
- Cross-platform file lock for concurrent append safety
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


BASE_DIR = Path(__file__).parent
LEDGER_FILE = BASE_DIR / "participants_ledger.jsonl"
CURRENT_STATE_FILE = BASE_DIR / "participants_state.json"
SECRET_KEY = os.getenv("V91_UAPO_HMAC_KEY", "v91-uapo-seal-2026").encode("utf-8")


@contextmanager
def _locked_file_for_append(path: Path):
    """Best-effort cross-platform exclusive lock for append operations."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fh = path.open("a+", encoding="utf-8")
    try:
        if os.name == "nt":
            import msvcrt

            # Lock one byte at start; shared convention for this file in this process family.
            fh.seek(0)
            acquired = False
            for _ in range(50):
                try:
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    acquired = True
                    break
                except OSError:
                    time.sleep(0.05)
            if not acquired:
                raise TimeoutError("Could not acquire ledger lock")
            try:
                fh.seek(0, os.SEEK_END)
                yield fh
            finally:
                fh.flush()
                os.fsync(fh.fileno())
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            try:
                fh.seek(0, os.SEEK_END)
                yield fh
            finally:
                fh.flush()
                os.fsync(fh.fileno())
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    finally:
        fh.close()


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_state() -> dict:
    if CURRENT_STATE_FILE.exists():
        with CURRENT_STATE_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    return {"next_id": 1, "participants": {}}


def _save_state(state: dict) -> None:
    with CURRENT_STATE_FILE.open("w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())


def _append_ledger(entry: dict) -> None:
    canonical = json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    record_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    record_hmac = hmac.new(SECRET_KEY, record_hash.encode("utf-8"), hashlib.sha256).hexdigest()
    ledger_entry = {"record": entry, "hash": record_hash, "hmac": record_hmac}

    with _locked_file_for_append(LEDGER_FILE) as f:
        f.write(json.dumps(ledger_entry, sort_keys=True, ensure_ascii=False) + "\n")


def cmd_add(args: argparse.Namespace) -> None:
    state = _load_state()
    pid = state["next_id"]
    participant = {
        "id": pid,
        "name": args.name,
        "role": args.role,
        "public_key": args.public_key or "",
        "status": "active",
        "created_at": _timestamp(),
        "metadata": args.metadata or {},
    }
    state["participants"][str(pid)] = participant
    state["next_id"] += 1
    _save_state(state)
    _append_ledger({"action": "add", "participant": participant, "timestamp": _timestamp()})
    print(f"Participant added - ID {pid}")


def cmd_list(_: argparse.Namespace) -> None:
    state = _load_state()
    participants = state.get("participants", {})
    if not participants:
        print("No participants registered.")
        return
    for pid, data in participants.items():
        print(
            f"ID: {pid}\n"
            f"  Name: {data['name']}\n"
            f"  Role: {data['role']}\n"
            f"  Status: {data['status']}\n"
            f"  Created: {data['created_at']}\n"
        )


def cmd_deactivate(args: argparse.Namespace) -> None:
    state = _load_state()
    pid = str(args.id)
    participant = state["participants"].get(pid)
    if not participant:
        print(f"Participant with ID {args.id} not found.")
        return
    if participant["status"] == "inactive":
        print(f"Participant {args.id} is already inactive.")
        return

    participant["status"] = "inactive"
    participant["deactivated_at"] = _timestamp()
    _save_state(state)
    _append_ledger({"action": "deactivate", "participant_id": args.id, "timestamp": _timestamp()})
    print(f"Participant {args.id} deactivated.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="V91 UAPO - participant onboarding & audit ledger")
    sub = parser.add_subparsers(dest="command", required=True)

    add = sub.add_parser("add", help="Register a new participant/agent")
    add.add_argument("--name", required=True, help="Human-readable participant name")
    add.add_argument("--role", required=True, help="Role in the V91 framework")
    add.add_argument("--public-key", help="Optional public key for signing")
    add.add_argument("--metadata", type=json.loads, help="JSON metadata object")
    add.set_defaults(func=cmd_add)

    lst = sub.add_parser("list", help="List registered participants")
    lst.set_defaults(func=cmd_list)

    deact = sub.add_parser("deactivate", help="Mark a participant as inactive")
    deact.add_argument("--id", type=int, required=True, help="Participant ID")
    deact.set_defaults(func=cmd_deactivate)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
