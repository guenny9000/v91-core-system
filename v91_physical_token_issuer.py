#!/usr/bin/env python3
"""
V91 Physical Token Issuer
--------------------------
Purpose
   * Generate deterministic, cryptographically‑secured physical‑token
     descriptors that can be transcribed onto stone tablets, coins, or any
     haptic medium.
   * Each token is represented by:
       - a unique numeric ID
       - a human‑readable label
       - a SHA‑256 hash of the immutable token payload
       - an HMAC‑SHA256 signature (secret supplied via V91_TOKEN_HMAC_KEY)
   * The token record is appended to an append‑only WORM ledger
     (`physical_token_ledger.jsonl`).
   * An optional SVG file (`<label>.svg`) is generated – it can be printed
     or engraved as a visual representation of the token (e.g., a coin
     design).  The SVG is deterministic and contains the token ID and its
     hash as text, making the token verifiable without any digital
     infrastructure.

Usage examples
   python v91_physical_token_issuer.py create --label "Stein‑Tafel‑1" --desc "Grundgesetz der Gemeinschaft"
   python v91_physical_token_issuer.py list
   python v91_physical_token_issuer.py verify --id 3
"""

import argparse
import json
import os
import sys
import hashlib
import hmac
import uuid
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------
# Configuration (env overrides allowed)
# ---------------------------------------------------------------------
BASE_DIR = Path(__file__).parent
LEDGER_FILE = BASE_DIR / "physical_token_ledger.jsonl"
SVG_DIR = BASE_DIR / "token_svgs"
SECRET_KEY = os.getenv("V91_TOKEN_HMAC_KEY", "v91-token-hmac-2026").encode("utf-8")

# ---------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------
def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()

def _sign_record(record: dict) -> dict:
    """Create HMAC‑SHA256 over the canonical JSON representation and return
    a ledger entry containing `record`, `hash`, and `hmac`."""
    canonical = json.dumps(record, sort_keys=True, separators=(",", ":"))
    rec_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    rec_hmac = hmac.new(SECRET_KEY, rec_hash.encode("utf-8"), hashlib.sha256).hexdigest()
    return {"record": record, "hash": rec_hash, "hmac": rec_hmac}

def _append_ledger(entry: dict) -> None:
    LEDGER_FILE.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, sort_keys=True) + "\n")
        f.flush()
        os.fsync(f.fileno())

def _load_ledger() -> list:
    if not LEDGER_FILE.exists():
        return []
    entries = []
    with LEDGER_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries

# ---------------------------------------------------------------------
# SVG generation (deterministic, no external libs)
# ---------------------------------------------------------------------
def _generate_svg(token_id: int, label: str, token_hash: str) -> Path:
    """Create a simple circular coin‑like SVG containing the ID, label and hash.
    The output file is `token_svgs/<label>.svg` (spaces are replaced by '_' )."""
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    safe_label = label.replace(" ", "_")
    svg_path = SVG_DIR / f"{safe_label}.svg"
    radius = 100
    svg_content = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg width="{radius*2}" height="{radius*2}" xmlns="http://www.w3.org/2000/svg">
  <circle cx="{radius}" cy="{radius}" r="{radius}" fill="#f5deb3" stroke="#8b4513" stroke-width="4" />
  <text x="50%" y="40%" dominant-baseline="middle" text-anchor="middle" font-family="serif" font-size="24" fill="#000">ID {token_id}</text>
  <text x="50%" y="55%" dominant-baseline="middle" text-anchor="middle" font-family="serif" font-size="14" fill="#000">{label}</text>
  <text x="50%" y="70%" dominant-baseline="middle" text-anchor="middle" font-family="monospace" font-size="10" fill="#555">{token_hash[:16]}…</text>
</svg>'''
    with svg_path.open("w", encoding="utf-8") as f:
        f.write(svg_content)
    return svg_path

# ---------------------------------------------------------------------
# Command implementations
# ---------------------------------------------------------------------
def cmd_create(args: argparse.Namespace) -> None:
    # Load current ledger to determine next sequential ID
    entries = _load_ledger()
    next_id = (max((e["record"]["id"] for e in entries), default=0) + 1)
    token_record = {
        "id": next_id,
        "label": args.label,
        "description": args.desc or "",
        "created_at": _timestamp(),
    }
    signed_entry = _sign_record(token_record)
    _append_ledger(signed_entry)
    # Generate SVG for physical rendering
    svg_path = _generate_svg(next_id, args.label, signed_entry["hash"])
    print(f"Token created – ID {next_id}\nSVG written to {svg_path}\nHMAC: {signed_entry['hmac']}")

def cmd_list(_: argparse.Namespace) -> None:
    entries = _load_ledger()
    if not entries:
        print("No tokens recorded.")
        return
    for e in entries:
        rec = e["record"]
        print(f"ID: {rec['id']} | Label: {rec['label']} | Created: {rec['created_at']} | HMAC: {e['hmac'][:12]}…")

def cmd_verify(args: argparse.Namespace) -> None:
    entries = _load_ledger()
    for e in entries:
        if e["record"]["id"] == args.id:
            # Re‑compute hash & HMAC to verify integrity
            rec = e["record"]
            recomputed = _sign_record(rec)
            if recomputed["hash"] == e["hash"] and recomputed["hmac"] == e["hmac"]:
                print(f"Token ID {args.id} is VALID – integrity confirmed.")
            else:
                print(f"Token ID {args.id} FAILED verification! "
                      f"(tampered record or wrong secret)")
            return
    print(f"Token ID {args.id} not found.")

# ---------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="V91 Physical Token Issuer – deterministic, audit‑secure tokens")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create", help="Create a new physical token")
    create.add_argument("--label", required=True, help="Human‑readable label for the token (e.g., \"Stein‑Tafel‑1\")")
    create.add_argument("--desc", help="Optional longer description")
    create.set_defaults(func=cmd_create)

    lst = sub.add_parser("list", help="List all issued tokens")
    lst.set_defaults(func=cmd_list)

    verify = sub.add_parser("verify", help="Verify integrity of a token by ID")
    verify.add_argument("--id", type=int, required=True, help="Numeric token ID to verify")
    verify.set_defaults(func=cmd_verify)

    return parser

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
